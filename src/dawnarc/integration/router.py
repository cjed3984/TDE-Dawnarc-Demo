"""API para Hermes (docs/contrato_hermes.md).

La clave X-API-Key la exige main.py al montar este router (require_integration_key):
no hace falta repetirla en cada endpoint.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dawnarc.db import get_session, utcnow
from dawnarc.errors import DomainError
from dawnarc.models import Customer, Order, OrderStatus, Product, TelegramNotification
from dawnarc.orders import registrations, service
from dawnarc.orders.profile import build_profile
from dawnarc.orders.schemas import (
    PHONE_PATTERN,
    IntegrationOrder,
    RegistrationForm,
    TelegramOrder,
)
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


def _save(session: Session, create: Callable[[], tuple[Order, bool]]) -> tuple[Order, bool]:
    try:
        order, created = create()
        session.commit()
    except IntegrityError:
        # Dos reintentos a la vez: gana el primero y este devuelve su pedido.
        session.rollback()
        order, created = create()
        session.commit()
    return order, created


_REPEATED = DomainError("EXTERNAL_ID_REPETIDO", "Ese external_id ya se ha usado.", 422)


@router.post("/orders", status_code=201)
def create_order(data: IntegrationOrder, response: Response, session: Db) -> dict[str, Any]:
    order, created = _save(
        session, lambda: service.create_integration_order(session, data, data.external_id)
    )
    if not created:
        # No revelar el pedido de otro teléfono aunque repita su external_id.
        if order.customer is None or order.customer.phone != data.customer_phone:
            raise _REPEATED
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


def _one_order(session: Session, reference: str, *owner: Any) -> dict[str, Any]:
    order = session.scalar(
        select(Order).join(Customer).where(Order.reference == reference.upper(), *owner)
    )
    if order is None:
        raise DomainError("NO_ENCONTRADO", "No encuentro ese pedido.", 404)
    return _status(order)


def _orders_of(session: Session, *owner: Any) -> list[Order]:
    return list(
        session.scalars(
            select(Order)
            .join(Customer)
            .where(*owner)
            .order_by(Order.created_at.desc(), Order.id.desc())
        )
    )


Limit = Annotated[int, Query(ge=1, le=10)]


@router.get("/orders/{reference}")
def order_status(reference: str, phone: PhoneQuery, session: Db) -> dict[str, Any]:
    return _one_order(session, reference, Customer.phone == phone)


@router.get("/orders")
def last_orders(phone: PhoneQuery, session: Db, limit: Limit = 3) -> list[dict[str, Any]]:
    return [_status(o) for o in _orders_of(session, Customer.phone == phone)[:limit]]


# --- Telegram (contrato §7) ---
# La identidad la pone el plugin de Hermes en esta cabecera; el modelo no puede cambiarla.
TelegramId = Annotated[str, Header(alias="X-Telegram-User-Id", pattern=r"^[0-9]{1,20}$")]


# Aún no está dado de alta: que no parezca que ya puede pedir.
PENDING_MESSAGE = (
    "He enviado tus datos a revisión. Tu alta está pendiente de aprobación por el equipo de "
    "DawnArc: en cuanto la aprueben te escribo por aquí y ya podrás hacer pedidos."
)

# Plantilla del alta: el cliente la copia, la rellena y la devuelve en un solo mensaje.
REGISTRATION_TEMPLATE = (
    "Copia este mensaje, rellénalo y envíamelo:\n\n"
    "Negocio: \n"
    "CIF: \n"
    "Dirección de entrega: \n"
    "Ciudad: \n"
    "Persona de contacto: \n"
    "Teléfono (con prefijo, p. ej. 34600000000): "
)


def _me(session: Session, telegram_user_id: str) -> dict[str, Any]:
    status, registration = registrations.account(session, telegram_user_id)
    customer = registration.customer if status == "VERIFICADO" and registration else None
    profile = None
    reason = registration.review_note if status == "RECHAZADA" and registration else None
    if customer is not None:
        orders = [
            o
            for o in _orders_of(session, Customer.id == customer.id)
            if o.status is not OrderStatus.CANCELADO
        ]
        profile = build_profile(
            (
                (
                    o.created_at,
                    [
                        (ln.product.code, ln.product.name, ln.quantity)
                        for ln in o.lines
                        if ln.product
                    ],
                )
                for o in orders
            ),
            utcnow().date(),
        )
        profile["last_order"] = _status(orders[0]) if orders else None
        message = f"¡Hola de nuevo, {customer.name}! " + (
            "¿Te preparo lo de siempre?" if profile["usual_products"] else "¿Qué te preparo?"
        )
    elif status == "PENDIENTE":
        message = PENDING_MESSAGE
    elif status == "RECHAZADA":
        message = (
            f"No hemos podido aprobar tu alta: {reason}. Puedes volver a enviarla corregida.\n\n"
            + REGISTRATION_TEMPLATE
        )
    else:
        message = (
            "¡Hola! Para hacer pedidos primero tengo que darte de alta; una persona del equipo "
            "revisa los datos para que nadie pueda pedir en tu nombre. " + REGISTRATION_TEMPLATE
        )
    return {
        "status": status,
        "customer": {"name": customer.name, "city": customer.city} if customer else None,
        "rejection_reason": reason,
        "profile": profile,
        "message_for_customer": message,
    }


@router.get("/telegram/me")
def telegram_me(telegram_id: TelegramId, session: Db) -> dict[str, Any]:
    return _me(session, telegram_id)


@router.post("/telegram/registrations", status_code=201)
def telegram_register(
    form: RegistrationForm, telegram_id: TelegramId, session: Db
) -> dict[str, Any]:
    registrations.submit(session, telegram_id, form)
    session.commit()
    return _me(session, telegram_id)


@router.post("/telegram/orders", status_code=201)
def telegram_create_order(
    data: TelegramOrder, telegram_id: TelegramId, response: Response, session: Db
) -> dict[str, Any]:
    customer = registrations.verified_customer(session, telegram_id)
    # Prefijo por cuenta: el mismo id de dos cuentas son dos pedidos.
    external_id = f"tg:{telegram_id}:{data.external_id or uuid4().hex}"
    order, created = _save(
        session,
        lambda: service.create_integration_order(session, data, external_id, customer),
    )
    if not created:
        if order.customer_id != customer.id:
            raise _REPEATED
        response.status_code = 200
    return _order_result(session, order)


@router.get("/telegram/orders")
def telegram_orders(telegram_id: TelegramId, session: Db, limit: Limit = 3) -> list[dict[str, Any]]:
    customer = registrations.verified_customer(session, telegram_id)
    return [_status(o) for o in _orders_of(session, Customer.id == customer.id)[:limit]]


@router.get("/telegram/orders/{reference}")
def telegram_order(reference: str, telegram_id: TelegramId, session: Db) -> dict[str, Any]:
    customer = registrations.verified_customer(session, telegram_id)
    return _one_order(session, reference, Customer.id == customer.id)


# --- Avisos para Telegram (contrato_hermes.md §7.7): los envía el plugin de Hermes ---


@router.get("/telegram/notifications")
def telegram_notifications(session: Db) -> list[dict[str, Any]]:
    pending = session.scalars(
        select(TelegramNotification)
        .where(TelegramNotification.sent_at.is_(None))
        .order_by(TelegramNotification.id)
        .limit(20)
    )
    return [{"id": n.id, "telegram_user_id": n.telegram_user_id, "text": n.text} for n in pending]


@router.post("/telegram/notifications/{notification_id}/ack", status_code=204)
def telegram_notification_sent(notification_id: int, session: Db) -> Response:
    notification = session.get(TelegramNotification, notification_id)
    if notification is None:
        raise DomainError("NO_ENCONTRADO", "Ese aviso no existe.", 404)
    notification.sent_at = notification.sent_at or utcnow()  # idempotente
    session.commit()
    return Response(status_code=204)
