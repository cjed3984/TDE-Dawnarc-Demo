"""API de almacén (prefijo /api; rutas /api/warehouse/... y /api/heuristics). Sin ningún DELETE."""

from __future__ import annotations

import unicodedata
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from dawnarc.auth import can, require
from dawnarc.db import get_session
from dawnarc.models import (
    Customer,
    Inventory,
    Location,
    MovementReason,
    Order,
    PickingRoute,
    PickingRouteStop,
    Product,
    RouteStatus,
    StockMovement,
    StopStatus,
    User,
)
from dawnarc.warehouse import service
from dawnarc.warehouse.schemas import (
    ConfirmIn,
    MovementIn,
    PreviewIn,
    RecalculateIn,
    RouteIn,
    RouteStatusIn,
)

router = APIRouter(prefix="/api", tags=["almacén"])

Db = Annotated[Session, Depends(get_session)]
Viewer = Annotated[User, Depends(require("warehouse.view"))]
StockViewer = Annotated[User, Depends(require("stock.view"))]
Generator = Annotated[User, Depends(require("routes.generate"))]


@router.get("/heuristics")
def heuristics(_: Viewer) -> list[dict[str, str]]:
    return [
        {"key": key, "name": name, "description": description}
        for key, (name, description) in service.HEURISTIC_INFO.items()
    ]


@router.get("/warehouse/layout")
def layout(session: Db, _: Viewer) -> dict[str, Any]:
    _id, plan = service.current_layout(session)
    return {
        "n_aisles": plan.n_aisles,
        "positions_per_aisle": plan.positions_per_aisle,
        "location_length": plan.location_length,
        "aisle_spacing": plan.aisle_spacing,
        "depot_x": plan.depot_x,
        "aisle_length": round(plan.aisle_length, 3),
        "aisle_x": [plan.aisle_x(i) for i in range(plan.n_aisles)],
    }


def _stock_rows(session: Session) -> list[Inventory]:
    query = (
        select(Inventory)
        .join(Location)
        .options(selectinload(Inventory.product), selectinload(Inventory.location))
        .order_by(Location.code)
    )
    return list(session.scalars(query))


@router.get("/warehouse/locations")
def locations(session: Db, _: StockViewer) -> list[dict[str, Any]]:
    content: dict[int, list[dict[str, Any]]] = {}
    for row in _stock_rows(session):
        content.setdefault(row.location_id, []).append(
            {
                "product_id": row.product_id,
                "code": row.product.code,
                "name": row.product.name,
                "stock": row.stock,
            }
        )
    return [
        {
            "id": loc.id,
            "code": loc.code,
            "aisle": loc.aisle,
            "position": loc.position,
            "side": loc.side,
            "capacity": loc.capacity,
            "products": content.get(loc.id, []),
        }
        for loc in session.scalars(select(Location).order_by(Location.code))
    ]


def _fold(text: str) -> str:
    """Minúsculas y sin tildes, para buscar."""
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


@router.get("/warehouse/products")
def products(
    session: Db,
    _: StockViewer,
    q: Annotated[str, Query(max_length=100)] = "",
    below_min: bool = False,
) -> list[dict[str, Any]]:
    places: dict[int, list[dict[str, Any]]] = {}
    for row in _stock_rows(session):
        places.setdefault(row.product_id, []).append(
            {"location_id": row.location_id, "code": row.location.code, "stock": row.stock}
        )
    needle = _fold(q.strip())
    result = []
    for p in session.scalars(select(Product).order_by(Product.code)):
        total = sum(place["stock"] for place in places.get(p.id, []))
        if needle and needle not in _fold(" ".join([p.code, p.name, *p.aliases])):
            continue
        if below_min and total >= p.min_stock:
            continue
        result.append(
            {
                "id": p.id,
                "code": p.code,
                "name": p.name,
                "unit": p.unit,
                "min_stock": p.min_stock,
                "stock": total,
                "below_min": total < p.min_stock,
                "locations": places.get(p.id, []),
            }
        )
    return result


def _movements(
    session: Session,
    *,
    limit: int,
    movement_id: int | None = None,
    product_id: int | None = None,
    order_id: int | None = None,
) -> list[dict[str, Any]]:
    query = (
        select(StockMovement, Product, Location.code, Order.reference, User.name)
        .join(Product, Product.id == StockMovement.product_id)
        .join(Location, Location.id == StockMovement.location_id)
        .join(User, User.id == StockMovement.user_id)
        .outerjoin(Order, Order.id == StockMovement.order_id)
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .limit(limit)
    )
    if movement_id is not None:
        query = query.where(StockMovement.id == movement_id)
    if product_id is not None:
        query = query.where(StockMovement.product_id == product_id)
    if order_id is not None:
        query = query.where(StockMovement.order_id == order_id)
    return [
        {
            "id": m.id,
            "created_at": m.created_at,
            "product_id": m.product_id,
            "product_code": product.code,
            "product_name": product.name,
            "location_code": location_code,
            "quantity": m.quantity,
            "reason": m.reason,
            "order_id": m.order_id,
            "order_reference": reference,
            "user_name": user_name,
            "note": m.note,
        }
        for m, product, location_code, reference, user_name in session.execute(query)
    ]


@router.get("/warehouse/movements")
def movements(
    session: Db,
    _: StockViewer,
    product_id: int | None = None,
    order_id: int | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[dict[str, Any]]:
    return _movements(session, limit=limit, product_id=product_id, order_id=order_id)


@router.post("/warehouse/movements", status_code=201)
def create_movement(
    body: MovementIn,
    session: Db,
    user: Annotated[User, Depends(require("stock.adjust"))],
) -> dict[str, Any]:
    movement = service.add_movement(
        session,
        user,
        body.product_id,
        body.location_id,
        body.quantity,
        MovementReason(body.reason),
        body.note or None,
    )
    session.commit()
    return _movements(session, limit=1, movement_id=movement.id)[0]


@router.get("/warehouse/orders/{order_id}/pick-list")
def pick_list(order_id: int, session: Db, _: Viewer) -> dict[str, Any]:
    return service.pick_list(session, order_id)


@router.post("/warehouse/orders/{order_id}/compare")
def compare(
    order_id: int, session: Db, _: Annotated[User, Depends(require("routes.compare"))]
) -> dict[str, Any]:
    return service.compare(session, order_id)


@router.get("/warehouse/simulator/orders")
def simulator_orders(session: Db, user: Viewer) -> list[dict[str, Any]]:
    """Pedidos simulables. El cliente solo lo ve quien puede ver pedidos (el mozo, no)."""
    query = select(Order).options(selectinload(Order.lines)).order_by(Order.reference)
    names: dict[int, str] = {}
    if can(user, "orders.view"):
        names = {c.id: c.name for c in session.scalars(select(Customer))}
    return [
        {
            "id": order.id,
            "reference": order.reference,
            "customer_name": names.get(order.customer_id or 0),
            "n_lines": len(order.lines),
        }
        for order in session.scalars(query)
        if any(line.product_id for line in order.lines)
    ]


@router.post("/warehouse/orders/{order_id}/preview")
def preview(order_id: int, session: Db, _: Viewer, body: PreviewIn | None = None) -> dict[str, Any]:
    return service.preview(session, order_id, body.heuristic if body else None)


def _summary(session: Session, route: PickingRoute) -> dict[str, Any]:
    order = session.get(Order, route.order_id)
    operator = session.get(User, route.assigned_user_id) if route.assigned_user_id else None
    return {
        "id": route.id,
        "order_id": route.order_id,
        "order_reference": order.reference if order else None,
        "heuristic": route.heuristic,
        "heuristic_name": service.HEURISTIC_INFO[route.heuristic][0],
        "status": route.status,
        "distance": route.distance,
        "baseline_distance": route.baseline_distance,
        "improvement_pct": route.improvement_pct,
        "assigned_user_id": route.assigned_user_id,
        "assigned_user_name": operator.name if operator else None,
        "replaces_route_id": route.replaces_route_id,
        "created_at": route.created_at,
        "n_stops": len(route.stops),
        "n_picked": sum(s.status == StopStatus.RECOGIDA for s in route.stops),
    }


def _detail(session: Session, route_id: int, user: User) -> dict[str, Any]:
    route = service.get_route(session, route_id, user)
    waypoints, indices = service.route_path(session, route)
    return {
        **_summary(session, route),
        "shortages": route.shortages,
        "waypoints": waypoints,
        "stops": [
            {
                "seq": s.seq,
                "location_id": s.location_id,
                "location_code": s.location.code,
                "aisle": s.location.aisle,
                "position": s.location.position,
                "side": s.location.side,
                "items": s.items,
                "status": s.status,
                "confirmed_at": s.confirmed_at,
                "waypoint_index": index,
            }
            for s, index in zip(route.stops, indices, strict=True)
        ],
    }


@router.post("/warehouse/orders/{order_id}/routes", status_code=201)
def create_route(
    order_id: int, session: Db, user: Generator, body: RouteIn | None = None
) -> dict[str, Any]:
    body = body or RouteIn()
    route_id = service.create_picking_route(
        session, order_id, user.id, body.heuristic, body.assigned_user_id
    )
    session.commit()
    return _detail(session, route_id, user)


@router.get("/warehouse/routes")
def routes(
    session: Db,
    user: Viewer,
    order_id: int | None = None,
    status: RouteStatus | None = None,
    assigned_user_id: int | None = None,
) -> list[dict[str, Any]]:
    query = (
        select(PickingRoute)
        .options(selectinload(PickingRoute.stops).selectinload(PickingRouteStop.location))
        .order_by(PickingRoute.id.desc())
    )
    if not can(user, "routes.view_all"):
        query = query.where(PickingRoute.assigned_user_id == user.id)
    if order_id is not None:
        query = query.where(PickingRoute.order_id == order_id)
    if status is not None:
        query = query.where(PickingRoute.status == status)
    if assigned_user_id is not None:
        query = query.where(PickingRoute.assigned_user_id == assigned_user_id)
    return [_summary(session, route) for route in session.scalars(query)]


@router.get("/warehouse/routes/{route_id}")
def route_detail(route_id: int, session: Db, user: Viewer) -> dict[str, Any]:
    return _detail(session, route_id, user)


@router.post("/warehouse/routes/{route_id}/recalculate", status_code=201)
def recalculate(
    route_id: int, session: Db, user: Generator, body: RecalculateIn | None = None
) -> dict[str, Any]:
    new_id = service.recalculate_route(session, route_id, user, body.heuristic if body else None)
    session.commit()
    return _detail(session, new_id, user)


@router.patch("/warehouse/routes/{route_id}/status")
def set_route_status(
    route_id: int, body: RouteStatusIn, session: Db, user: Generator
) -> dict[str, Any]:
    service.cancel_route(session, route_id, user)
    session.commit()
    return _detail(session, route_id, user)


@router.post("/warehouse/routes/{route_id}/start")
def start(
    route_id: int,
    session: Db,
    user: Annotated[User, Depends(require("routes.confirm_stop"))],
) -> dict[str, Any]:
    service.start_route(session, route_id, user)
    session.commit()
    session.expire_all()
    return _detail(session, route_id, user)


@router.post("/warehouse/routes/{route_id}/stops/{seq}/confirm")
def confirm(
    route_id: int,
    seq: int,
    body: ConfirmIn,
    session: Db,
    user: Annotated[User, Depends(require("routes.confirm_stop"))],
) -> dict[str, Any]:
    service.confirm_stop(session, route_id, seq, body.scanned_code, user)
    session.commit()
    session.expire_all()  # los UPDATE directos: releer antes de responder
    return _detail(session, route_id, user)
