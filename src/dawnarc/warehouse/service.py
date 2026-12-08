"""Servicio de almacén: stock, lista de preparación y rutas. Contrato CLAUDE.md §7.1.

Ninguna función hace commit (lo hace quien llama). Las escrituras que compiten entre sí
usan `UPDATE ... WHERE estado = ...`, así un doble toque en el móvil no descuenta dos veces.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import CursorResult, Update, select, update
from sqlalchemy.orm import Session

from dawnarc import routing
from dawnarc.auth import can
from dawnarc.config import settings
from dawnarc.db import utcnow
from dawnarc.errors import DomainError
from dawnarc.models import (
    Inventory,
    Location,
    MovementReason,
    Order,
    OrderEvent,
    OrderStatus,
    PickingRoute,
    PickingRouteStop,
    Product,
    RouteStatus,
    StockMovement,
    StopStatus,
    User,
    WarehouseLayoutRow,
)
from dawnarc.warehouse.allocation import Allocation, LineRequest, Shortage, StockEntry, allocate
from dawnarc.warehouse.geometry import WarehouseLayout

# `orders.service` se importa dentro de las funciones: Pedidos importa este módulo y
# viceversa, y un import arriba haría un ciclo que depende de quién se cargue primero.

HEURISTIC_INFO = {
    "best": ("La mejor", "Calcula todas las demás y se queda con la más corta."),
    "s_shape": ("Forma de S", "Recorre enteros los pasillos con productos, en zigzag."),
    "return": ("Retorno", "Entra en cada pasillo por delante y sale por el mismo sitio."),
    "midpoint": ("Punto medio", "Ataca cada pasillo desde delante o detrás hasta la mitad."),
    "largest_gap": ("Mayor espacio", "Evita en cada pasillo el tramo vacío más largo."),
    "combined": ("Combinada", "Decide pasillo a pasillo si atravesarlo o dar la vuelta."),
}
ACTIVE = (RouteStatus.GENERADA, RouteStatus.EN_CURSO)


def _not_found(what: str) -> DomainError:
    return DomainError("NO_ENCONTRADO", f"{what} no existe.", status=404)


def _changed(session: Session, statement: Update) -> bool:
    """Ejecuta un UPDATE condicionado y dice si ha cambiado alguna fila."""
    result = session.execute(statement)
    assert isinstance(result, CursorResult)
    return result.rowcount > 0


def current_layout(session: Session) -> tuple[int, WarehouseLayout]:
    row = session.scalar(select(WarehouseLayoutRow).order_by(WarehouseLayoutRow.id.desc()))
    if row is None:
        raise DomainError("SIN_PLANO", "No hay ningún plano de almacén cargado.")
    return row.id, _layout(row)


def _layout(row: WarehouseLayoutRow) -> WarehouseLayout:
    return WarehouseLayout(
        row.n_aisles,
        row.positions_per_aisle,
        row.location_length,
        row.aisle_spacing,
        row.depot_x,
    )


def _free_stock(session: Session, *, excluding_order: int | None = None) -> list[StockEntry]:
    """Stock menos lo apartado por las rutas activas (de otros pedidos)."""
    # DECISIÓN: el stock se descuenta al completar la ruta, así que mientras tanto se
    # reserva; sin esto dos rutas asignarían las mismas unidades.
    query = select(PickingRouteStop).join(PickingRoute).where(PickingRoute.status.in_(ACTIVE))
    if excluding_order is not None:
        query = query.where(PickingRoute.order_id != excluding_order)
    reserved: dict[tuple[int, int], int] = {}
    for stop in session.scalars(query):
        for item in stop.items:
            key = (item["product_id"], stop.location_id)
            reserved[key] = reserved.get(key, 0) + item["quantity"]
    return [
        StockEntry(
            row.location_id,
            row.product_id,
            max(0, row.stock - reserved.get((row.product_id, row.location_id), 0)),
        )
        for row in session.scalars(select(Inventory))
    ]


def check_availability(session: Session, lines: list[tuple[int, int]]) -> dict[int, int]:
    """Recibe [(product_id, quantity)] y devuelve {product_id: unidades_disponibles}."""
    available = {product_id: 0 for product_id, _ in lines}
    for entry in _free_stock(session):
        if entry.product_id in available:
            available[entry.product_id] += entry.stock
    return available


def _get_order(session: Session, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise _not_found("El pedido")
    return order


@dataclass
class _Plan:
    """Lo que hace falta para calcular rutas de un pedido."""

    layout_id: int
    layout: WarehouseLayout
    allocations: list[Allocation]
    shortages: list[Shortage]
    picks: list[routing.PickPoint]  # una por ubicación, en el orden de las líneas
    locations: dict[int, Location]
    products: dict[int, Product]


def _plan(session: Session, order: Order) -> _Plan:
    layout_id, layout = current_layout(session)
    locations = {loc.id: loc for loc in session.scalars(select(Location))}
    products = {p.id: p for p in session.scalars(select(Product))}
    # una línea sin producto reconocido (id 0) sale como faltante, no se pierde en silencio
    lines = [LineRequest(ln.id, ln.product_id or 0, ln.quantity) for ln in order.lines]
    allocations, shortages = allocate(
        lines,
        _free_stock(session, excluding_order=order.id),
        layout,
        {i: (loc.aisle, loc.position) for i, loc in locations.items()},
    )
    picks = [
        routing.PickPoint(
            i,
            locations[i].aisle,
            locations[i].position,
            locations[i].side,
            layout.position_y(locations[i].position),
        )
        for i in dict.fromkeys(a.location_id for a in allocations)
    ]
    return _Plan(layout_id, layout, allocations, shortages, picks, locations, products)


def _improvement(baseline: float, distance: float) -> float:
    return round((baseline - distance) / baseline * 100, 2) if baseline else 0.0


def _shortages_json(order: Order, plan: _Plan) -> list[dict[str, Any]]:
    texts = {ln.id: ln.product_text for ln in order.lines}
    return [
        {
            **asdict(s),
            "product_id": s.product_id or None,
            "product_name": plan.products[s.product_id].name
            if s.product_id in plan.products
            else texts[s.line_id],
        }
        for s in plan.shortages
    ]


def pick_list(session: Session, order_id: int) -> dict[str, Any]:
    order = _get_order(session, order_id)
    plan = _plan(session, order)
    short = {s.line_id: s for s in plan.shortages}
    lines = []
    for line in order.lines:
        product = plan.products.get(line.product_id or 0)
        lines.append(
            {
                "line_id": line.id,
                "product_id": line.product_id,
                "product_code": product.code if product else None,
                "product_name": product.name if product else line.product_text,
                "quantity": line.quantity,
                "shortage": line.id in short,
                "available": short[line.id].available if line.id in short else None,
                "locations": [
                    {
                        "location_id": a.location_id,
                        "code": plan.locations[a.location_id].code,
                        "quantity": a.quantity,
                    }
                    for a in plan.allocations
                    if a.line_id == line.id
                ],
            }
        )
    return {"order_id": order.id, "reference": order.reference, "lines": lines}


def compare(session: Session, order_id: int) -> dict[str, Any]:
    """Todas las heurísticas sin guardar nada, de menor a mayor distancia."""
    order = _get_order(session, order_id)
    plan = _plan(session, order)
    baseline = routing.compute_baseline(plan.layout, plan.picks).distance
    results = [
        {
            "heuristic": key,
            "name": HEURISTIC_INFO[key][0]
            + (f" ({HEURISTIC_INFO[route.heuristic][0]})" if key == "best" else ""),
            "distance": round(route.distance, 3),
            "improvement_pct": _improvement(baseline, route.distance),
        }
        for key, route in routing.compare_heuristics(plan.layout, plan.picks).items()
    ]
    results.sort(key=lambda r: r["distance"])
    return {
        "order_id": order.id,
        "reference": order.reference,
        "baseline_distance": round(baseline, 3),
        "results": results,
        "shortages": _shortages_json(order, plan),
    }


def _check_heuristic(heuristic: str | None) -> str:
    key = heuristic or settings.default_heuristic
    if key not in routing.HEURISTICS:
        raise DomainError("HEURISTICA_DESCONOCIDA", f"No conozco la heurística «{key}».", 422)
    return key


def _items(order: Order, plan: _Plan) -> dict[int, list[dict[str, Any]]]:
    """location_id -> lo que se recoge allí."""
    product_of_line = {ln.id: ln.product_id for ln in order.lines}
    items: dict[int, list[dict[str, Any]]] = {}
    for a in plan.allocations:
        product = plan.products[product_of_line[a.line_id] or 0]
        items.setdefault(a.location_id, []).append(
            {
                "line_id": a.line_id,
                "product_id": product.id,
                "product_code": product.code,
                "product_name": product.name,
                "unit": product.unit,
                "quantity": a.quantity,
            }
        )
    return items


def _split_at_stops(
    waypoints: list[tuple[float, float]], stops: list[tuple[float, float]]
) -> list[int]:
    """Añade al trazado un punto en cada parada y devuelve su índice, en orden de visita."""
    indices: list[int] = []
    i = 0
    for x, y in stops:
        while waypoints[i] != (x, y):
            (ax, ay), (bx, by) = waypoints[i], waypoints[i + 1]
            if ax == x == bx and min(ay, by) < y < max(ay, by):
                waypoints.insert(i + 1, (x, y))
            i += 1
        indices.append(i)
    return indices


def preview(session: Session, order_id: int, heuristic: str | None = None) -> dict[str, Any]:
    """Ruta de un pedido sin guardar nada (simulador)."""
    order = _get_order(session, order_id)
    key = _check_heuristic(heuristic)
    plan = _plan(session, order)
    if not plan.picks:
        raise DomainError("SIN_STOCK", "No hay stock de ningún producto del pedido.")
    route = routing.compute_route(plan.layout, plan.picks, key)
    baseline = routing.compute_baseline(plan.layout, plan.picks).distance
    picks = {p.location_id: p for p in plan.picks}
    waypoints = [(w.x, w.y) for w in route.waypoints]
    indices = _split_at_stops(
        waypoints,
        [(plan.layout.aisle_x(picks[i].aisle), picks[i].y) for i in route.visit_order],
    )
    items = _items(order, plan)
    # con «la mejor», lo que anda cada una (el Visitante no puede usar «Comparar»)
    comparison = (
        [
            {"heuristic": k, "name": HEURISTIC_INFO[k][0], "distance": round(r.distance, 3)}
            for k, r in routing.compare_heuristics(plan.layout, plan.picks).items()
            if k != "best"
        ]
        if key == "best"
        else []
    )
    return {
        "comparison": sorted(comparison, key=lambda r: r["distance"]),
        "order_id": order.id,
        "reference": order.reference,
        "heuristic": key,
        "winner": route.heuristic,
        "winner_name": HEURISTIC_INFO[route.heuristic][0],
        "distance": round(route.distance, 3),
        "baseline_distance": round(baseline, 3),
        "improvement_pct": _improvement(baseline, route.distance),
        "waypoints": [{"x": round(x, 3), "y": round(y, 3)} for x, y in waypoints],
        "stops": [
            {
                "seq": seq,
                "location_code": plan.locations[location_id].code,
                "aisle": plan.locations[location_id].aisle,
                "position": plan.locations[location_id].position,
                "side": plan.locations[location_id].side,
                "items": items[location_id],
                "waypoint_index": index,
            }
            for seq, (location_id, index) in enumerate(
                zip(route.visit_order, indices, strict=True), start=1
            )
        ],
        "shortages": _shortages_json(order, plan),
    }


def route_path(session: Session, route: PickingRoute) -> tuple[list[dict[str, float]], list[int]]:
    """Trazado guardado con un punto en cada parada, y el índice de cada una (por `seq`)."""
    row = session.get(WarehouseLayoutRow, route.layout_id)
    assert row is not None
    waypoints = [(w["x"], w["y"]) for w in route.waypoints]
    plan = _layout(row)
    # mismo redondeo que al guardar, para que las coordenadas casen exactamente
    stops = [
        (round(plan.aisle_x(s.location.aisle), 3), round(plan.position_y(s.location.position), 3))
        for s in route.stops
    ]
    indices = _split_at_stops(waypoints, stops)
    return [{"x": x, "y": y} for x, y in waypoints], indices


def _save_route(
    session: Session,
    order: Order,
    user_id: int,
    heuristic: str,
    assigned_user_id: int | None,
    replaces_route_id: int | None = None,
) -> int:
    plan = _plan(session, order)
    if not plan.picks:
        raise DomainError("SIN_STOCK", "No hay stock de ningún producto del pedido.")
    route = routing.compute_route(plan.layout, plan.picks, heuristic)
    baseline = routing.compute_baseline(plan.layout, plan.picks).distance
    items = _items(order, plan)
    row = PickingRoute(
        order_id=order.id,
        layout_id=plan.layout_id,
        heuristic=route.heuristic,  # con «la mejor», la que ha ganado
        status=RouteStatus.GENERADA,
        distance=round(route.distance, 3),
        baseline_distance=round(baseline, 3),
        improvement_pct=_improvement(baseline, route.distance),
        waypoints=[{"x": round(w.x, 3), "y": round(w.y, 3)} for w in route.waypoints],
        shortages=_shortages_json(order, plan),
        assigned_user_id=assigned_user_id,
        replaces_route_id=replaces_route_id,
        created_by=user_id,
        stops=[
            PickingRouteStop(seq=seq, location_id=location_id, items=items[location_id])
            for seq, location_id in enumerate(route.visit_order, start=1)
        ],
    )
    session.add(row)
    session.flush()
    return row.id


def create_picking_route(
    session: Session,
    order_id: int,
    user_id: int,
    heuristic: str | None = None,
    assigned_user_id: int | None = None,
) -> int:
    """Genera y guarda la ruta del pedido (estado del pedido → EN_PREPARACION). Devuelve route_id.
    Lanza DomainError('PEDIDO_NO_CONFIRMADO') si el pedido no está CONFIRMADO."""
    order = _get_order(session, order_id)
    key = _check_heuristic(heuristic)
    user = session.get(User, user_id)
    if user is None:
        raise _not_found("El usuario")
    if assigned_user_id is not None:
        operator = session.get(User, assigned_user_id)
        if operator is None or not can(operator, "routes.confirm_stop"):
            raise DomainError("OPERARIO_NO_VALIDO", "Asigna la ruta a un mozo o encargado.", 422)
    # primero el cambio de estado: bloquea la escritura y evita dos rutas a la vez
    if not _changed(
        session,
        update(Order)
        .where(Order.id == order_id, Order.status == OrderStatus.CONFIRMADO)
        .values(status=OrderStatus.EN_PREPARACION, updated_at=utcnow()),
    ):
        raise DomainError("PEDIDO_NO_CONFIRMADO", "Solo se puede preparar un pedido confirmado.")
    session.add(
        OrderEvent(
            order_id=order_id,
            from_status=OrderStatus.CONFIRMADO,
            to_status=OrderStatus.EN_PREPARACION,
            actor=user.name,
            note="Ruta de picking generada",
        )
    )
    return _save_route(session, order, user_id, key, assigned_user_id)


def get_route(session: Session, route_id: int, user: User) -> PickingRoute:
    route = session.get(PickingRoute, route_id)
    if route is None:
        raise _not_found("La ruta")
    if not can(user, "routes.view_all") and route.assigned_user_id != user.id:
        raise DomainError("SIN_PERMISO", "Esta ruta no está asignada a ti.", status=403)
    return route


def _set_status(session: Session, route: PickingRoute, status: RouteStatus) -> None:
    """Cambia el estado solo si la ruta sigue activa."""
    if not _changed(
        session,
        update(PickingRoute)
        .where(PickingRoute.id == route.id, PickingRoute.status.in_(ACTIVE))
        .values(status=status, updated_at=utcnow()),
    ):
        raise DomainError("TRANSICION_NO_PERMITIDA", "Esta ruta ya está cerrada.")


def start_route(session: Session, route_id: int, user: User) -> None:
    """«Empezar ruta»: GENERADA → EN_CURSO. Repetirlo no cambia nada; cerrada, 409."""
    _set_status(session, get_route(session, route_id, user), RouteStatus.EN_CURSO)


def cancel_route(session: Session, route_id: int, user: User) -> None:
    from dawnarc.orders import service as orders_service

    route = get_route(session, route_id, user)
    _set_status(session, route, RouteStatus.ANULADA)
    orders_service.mark_route_cancelled(session, route.order_id, user.id)


def recalculate_route(session: Session, route_id: int, user: User, heuristic: str | None) -> int:
    """La ruta actual queda RECALCULADA y se crea otra; el pedido sigue en preparación."""
    old = get_route(session, route_id, user)
    key = _check_heuristic(heuristic)
    # DECISIÓN: con paradas ya recogidas, una ruta nueva haría repetir lo ya cogido.
    if old.status is RouteStatus.EN_CURSO:
        raise DomainError("RUTA_EN_CURSO", "La ruta ya está en curso: anúlala y genera otra.")
    _set_status(session, old, RouteStatus.RECALCULADA)
    order = _get_order(session, old.order_id)
    return _save_route(session, order, user.id, key, old.assigned_user_id, old.id)


def _move_stock(session: Session, product_id: int, location_id: int, quantity: int) -> None:
    """Suma (o resta) stock sin bajar nunca de 0."""
    if _changed(
        session,
        update(Inventory)
        .where(
            Inventory.product_id == product_id,
            Inventory.location_id == location_id,
            Inventory.stock + quantity >= 0,
        )
        .values(stock=Inventory.stock + quantity),
    ):
        return
    if quantity < 0:
        location = session.get(Location, location_id)
        product = session.get(Product, product_id)
        assert location is not None and product is not None
        raise DomainError(
            "STOCK_INSUFICIENTE",
            f"No hay stock suficiente de {product.name} en {location.code}. "
            "Revisa el inventario o recalcula la ruta.",
        )
    session.add(Inventory(product_id=product_id, location_id=location_id, stock=quantity))


def add_movement(
    session: Session,
    user: User,
    product_id: int,
    location_id: int,
    quantity: int,
    reason: MovementReason,
    note: str | None = None,
) -> StockMovement:
    """Entrada o ajuste manual, siempre con su movimiento."""
    if session.get(Product, product_id) is None:
        raise _not_found("El producto")
    if session.get(Location, location_id) is None:
        raise _not_found("La ubicación")
    _move_stock(session, product_id, location_id, quantity)
    movement = StockMovement(
        product_id=product_id,
        location_id=location_id,
        quantity=quantity,
        reason=reason,
        user_id=user.id,
        note=note,
    )
    session.add(movement)
    session.flush()
    return movement


def confirm_stop(
    session: Session, route_id: int, seq: int, scanned_code: str, user: User
) -> PickingRoute:
    """Escaneo simulado. En la última parada: salidas de stock y pedido PREPARADO."""
    from dawnarc.orders import service as orders_service

    route = get_route(session, route_id, user)
    if route.status not in ACTIVE:
        raise DomainError("TRANSICION_NO_PERMITIDA", "Esta ruta ya está cerrada.")
    stop = next((s for s in route.stops if s.seq == seq), None)
    if stop is None:
        raise _not_found("La parada")
    pending = [s for s in route.stops if s.status == StopStatus.PENDIENTE]
    if not pending or pending[0] is not stop:
        raise DomainError("PARADA_FUERA_DE_ORDEN", "Confirma primero la siguiente parada.")
    valid = {stop.location.code, *(item["product_code"] for item in stop.items)}
    if scanned_code.strip().upper() not in valid:
        raise DomainError("ESCANEO_INCORRECTO", "Ese código no es de esta parada. Revísalo.")

    now = utcnow()
    if not _changed(
        session,
        update(PickingRouteStop)
        .where(PickingRouteStop.id == stop.id, PickingRouteStop.status == StopStatus.PENDIENTE)
        .values(status=StopStatus.RECOGIDA, confirmed_at=now, confirmed_by=user.id),
    ):
        raise DomainError("PARADA_FUERA_DE_ORDEN", "Esa parada ya estaba confirmada.")

    status = RouteStatus.EN_CURSO if len(pending) > 1 else RouteStatus.COMPLETADA
    _set_status(session, route, status)

    if status == RouteStatus.COMPLETADA:
        for done in route.stops:
            for item in done.items:
                _move_stock(session, item["product_id"], done.location_id, -item["quantity"])
                session.add(
                    StockMovement(
                        product_id=item["product_id"],
                        location_id=done.location_id,
                        quantity=-item["quantity"],
                        reason=MovementReason.SALIDA_PEDIDO,
                        order_id=route.order_id,
                        user_id=user.id,
                    )
                )
        orders_service.mark_prepared(session, route.order_id, user.id)
    return route
