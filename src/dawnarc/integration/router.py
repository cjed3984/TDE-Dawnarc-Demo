"""API para Hermes (docs/contrato_hermes.md).

La clave X-API-Key la exige main.py al montar este router (require_integration_key):
no hace falta repetirla en cada endpoint.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dawnarc.db import get_session
from dawnarc.errors import DomainError
from dawnarc.models import Customer, Order, OrderStatus, Product
from dawnarc.orders import service
from dawnarc.orders.schemas import PHONE_PATTERN, IntegrationOrder
from dawnarc.warehouse import service as warehouse

router = APIRouter(prefix="/api/integration", tags=["integración"])

Db = Annotated[Session, Depends(get_session)]
PhoneQuery = Annotated[str, Query(pattern=PHONE_PATTERN)]


@router.get("/catalog")
def catalog(session: Db) -> list[dict[str, Any]]:
    products = session.scalars(select(Product).order_by(Product.code)).all()
    stock = warehouse.check_availability(session, [(p.id, 1) for p in products]) if products else {}
    return [
        {
            "code": p.code,
            "name": p.name,
            "unit": p.unit,
            "aliases": p.aliases,
            "available": stock.get(p.id, 0) > 0,
        }
        for p in products
    ]


def _order_result(session: Session, order: Order) -> dict[str, Any]:
    stock = service.stock_for(session, order.lines)
    return {
        "reference": order.reference,
        "status": order.status,
        "status_label": service.LABELS[order.status],
        "needs_review": order.status is OrderStatus.PENDIENTE_REVISION,
        "review_reasons": order.review_reasons,
        "lines": [
            {
                "product_text": ln.product_text,
                "product_code": ln.product.code if ln.product else None,
                "product_name": ln.product.name if ln.product else None,
                "quantity": ln.quantity,
                "matched": ln.product is not None,
                "available": ln.product is not None and stock.get(ln.product.id, 0) >= ln.quantity,
            }
            for ln in order.lines
        ],
        "message_for_customer": service.new_order_message(order),
    }


@router.post("/orders", status_code=201)
def create_order(data: IntegrationOrder, response: Response, session: Db) -> dict[str, Any]:
    try:
        order, created = service.create_integration_order(session, data)
        session.commit()
    except IntegrityError:
        # Dos reintentos a la vez: gana el primero y este devuelve su pedido.
        session.rollback()
        order, created = service.create_integration_order(session, data)
        session.commit()
    if not created:
        # No revelar el pedido de otro teléfono aunque repita su external_id.
        if order.customer is None or order.customer.phone != data.customer_phone:
            raise DomainError("EXTERNAL_ID_REPETIDO", "Ese external_id ya se ha usado.", 422)
        response.status_code = 200
    return _order_result(session, order)


def _status(order: Order) -> dict[str, Any]:
    return {
        "reference": order.reference,
        "status": order.status,
        "status_label": service.LABELS[order.status],
        "updated_at": order.updated_at,
        "lines": [
            {
                "product_name": ln.product.name if ln.product else ln.product_text,
                "quantity": ln.quantity,
            }
            for ln in order.lines
        ],
        "message_for_customer": service.status_message(order),
    }


@router.get("/orders/{reference}")
def order_status(reference: str, phone: PhoneQuery, session: Db) -> dict[str, Any]:
    order = session.scalar(
        select(Order)
        .join(Customer)
        .where(Order.reference == reference.upper(), Customer.phone == phone)
    )
    if order is None:
        raise DomainError("NO_ENCONTRADO", "No encuentro ese pedido.", 404)
    return _status(order)


@router.get("/orders")
def last_orders(
    phone: PhoneQuery, session: Db, limit: Annotated[int, Query(ge=1, le=10)] = 3
) -> list[dict[str, Any]]:
    orders = session.scalars(
        select(Order)
        .join(Customer)
        .where(Customer.phone == phone)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(limit)
    )
    return [_status(o) for o in orders]
