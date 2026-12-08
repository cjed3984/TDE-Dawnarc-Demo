"""API del panel para pedidos (prefijo /api)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from dawnarc.auth import require
from dawnarc.db import get_session
from dawnarc.models import (
    Customer,
    Order,
    OrderStatus,
    PickingRoute,
    Registration,
    RegistrationStatus,
    Role,
    RouteStatus,
    User,
)
from dawnarc.orders import registrations, service
from dawnarc.orders.schemas import (
    Approval,
    ManualOrder,
    Rejection,
    ReplaceLines,
    StatusChange,
)

router = APIRouter(prefix="/api", tags=["pedidos"])

Db = Annotated[Session, Depends(get_session)]


def _summary(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "reference": order.reference,
        "status": order.status,
        "source": order.source,
        "customer": order.customer.name if order.customer else None,
        "line_count": len(order.lines),
        "needs_review": order.status is OrderStatus.PENDIENTE_REVISION,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
    }


def _detail(session: Session, order: Order) -> dict[str, Any]:
    stock = service.stock_for(session, order.lines)
    route = session.scalar(
        select(PickingRoute)
        .where(
            PickingRoute.order_id == order.id,
            PickingRoute.status.not_in([RouteStatus.ANULADA, RouteStatus.RECALCULADA]),
        )
        .order_by(PickingRoute.id.desc())
        .limit(1)
    )
    return {
        **_summary(order),
        "customer_phone": order.customer.phone if order.customer else None,
        "raw_text": order.raw_text,
        "review_reasons": order.review_reasons,
        "lines": [
            {
                "id": ln.id,
                "product_id": ln.product_id,
                "product_code": ln.product.code if ln.product else None,
                "product_name": ln.product.name if ln.product else None,
                "product_text": ln.product_text,
                "quantity": ln.quantity,
                "confidence": ln.confidence,
                "available": stock.get(ln.product_id, 0) if ln.product_id else None,
            }
            for ln in order.lines
        ],
        "events": [
            {
                "from_status": e.from_status,
                "to_status": e.to_status,
                "actor": e.actor,
                "note": e.note,
                "created_at": e.created_at,
            }
            for e in order.events
        ],
        "route": {"id": route.id, "status": route.status} if route else None,
    }


@router.get("/orders", dependencies=[Depends(require("orders.view"))])
def list_orders(
    session: Db, status: OrderStatus | None = None, since: datetime | None = None
) -> list[dict[str, Any]]:
    query = (
        select(Order)
        .options(selectinload(Order.lines), selectinload(Order.customer))
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    if status:
        query = query.where(Order.status == status)
    if since:
        # >= para no perder cambios con la misma marca; el panel deduplica por id.
        query = query.where(
            Order.updated_at >= (since if since.tzinfo else since.replace(tzinfo=UTC))
        )
    return [_summary(o) for o in session.scalars(query)]


# La cuenta de visita es pública en clase: no ve datos personales (los de altas por Telegram
# pueden ser reales). El resto del pedido sí.
HIDDEN = "oculto"
PERSONAL = ("phone", "customer_phone", "telegram_user_id", "telegram_name", "tax_id", "address",
            "contact_name")  # fmt: skip


def _for(user: User, data: dict[str, Any]) -> dict[str, Any]:
    if user.role is not Role.VISITANTE:
        return data
    return {k: HIDDEN if k in PERSONAL and v is not None else v for k, v in data.items()}


@router.get("/orders/{order_id}")
def order_detail(
    order_id: int, session: Db, user: Annotated[User, Depends(require("orders.view"))]
) -> dict[str, Any]:
    return _for(user, _detail(session, service.get_order(session, order_id)))


@router.post("/orders", status_code=201)
def create_order(
    data: ManualOrder, session: Db, user: Annotated[User, Depends(require("orders.create"))]
) -> dict[str, Any]:
    order = service.create_manual_order(session, data, user)
    session.commit()
    return _detail(session, order)


@router.put("/orders/{order_id}/lines", dependencies=[Depends(require("orders.review"))])
def put_lines(order_id: int, data: ReplaceLines, session: Db) -> dict[str, Any]:
    order = service.replace_lines(session, order_id, data.lines)
    session.commit()
    return _detail(session, order)


@router.post("/orders/{order_id}/status")
def post_status(
    order_id: int,
    data: StatusChange,
    session: Db,
    user: Annotated[User, Depends(require("orders.update_status"))],
) -> dict[str, Any]:
    order = service.change_status(session, order_id, data.status, user, data.note)
    session.commit()
    return _detail(session, order)


@router.get("/customers")
def customers(
    session: Db, user: Annotated[User, Depends(require("orders.view"))]
) -> list[dict[str, Any]]:
    rows = session.scalars(select(Customer).order_by(Customer.name))
    return [_for(user, {"id": c.id, "name": c.name, "phone": c.phone}) for c in rows]


# --- Altas de clientes por Telegram (contrato_hermes.md §7.5) ---

Reviewer = Annotated[User, Depends(require("registrations.review"))]


def _registration(r: Registration) -> dict[str, Any]:
    fields = (
        "id telegram_user_id telegram_name business_name tax_id address city contact_name "
        "phone status customer_id review_note reviewed_by created_at reviewed_at"
    )
    return {
        **{name: getattr(r, name) for name in fields.split()},
        "customer": r.customer.name if r.customer else None,
    }


@router.get("/registrations")
def list_registrations(
    session: Db,
    user: Annotated[User, Depends(require("registrations.view"))],
    status: RegistrationStatus | None = None,
) -> list[dict[str, Any]]:
    query = select(Registration).order_by(Registration.created_at.desc(), Registration.id.desc())
    if status:
        query = query.where(Registration.status == status)
    return [_for(user, _registration(r)) for r in session.scalars(query)]


@router.post("/registrations/{registration_id}/approve")
def approve_registration(
    registration_id: int, data: Approval, session: Db, user: Reviewer
) -> dict[str, Any]:
    registration = registrations.approve(session, registration_id, data.customer_id, user)
    session.commit()
    return _registration(registration)


@router.post("/registrations/{registration_id}/reject")
def reject_registration(
    registration_id: int, data: Rejection, session: Db, user: Reviewer
) -> dict[str, Any]:
    registration = registrations.reject(session, registration_id, data.reason, user)
    session.commit()
    return _registration(registration)
