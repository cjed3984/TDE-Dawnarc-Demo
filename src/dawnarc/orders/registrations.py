"""Altas de clientes por Telegram (contrato_hermes.md §7). Ninguna función hace commit."""

from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from dawnarc.db import utcnow
from dawnarc.errors import DomainError
from dawnarc.models import Customer, Registration, RegistrationStatus, TelegramNotification, User
from dawnarc.orders.schemas import RegistrationForm

R = RegistrationStatus


def account(session: Session, telegram_user_id: str) -> tuple[str, Registration | None]:
    """(SIN_ALTA | PENDIENTE | RECHAZADA | VERIFICADO, alta que manda)."""
    rows = session.scalars(
        select(Registration)
        .where(Registration.telegram_user_id == telegram_user_id)
        .order_by(Registration.id.desc())
    ).all()
    if approved := next((r for r in rows if r.status is R.APROBADA), None):
        return "VERIFICADO", approved
    return (rows[0].status.value, rows[0]) if rows else ("SIN_ALTA", None)


def verified_customer(session: Session, telegram_user_id: str) -> Customer:
    status, registration = account(session, telegram_user_id)
    if status == "VERIFICADO" and registration and registration.customer:
        return registration.customer
    detail = {
        "PENDIENTE": "Tu alta está pendiente de aprobación por el equipo de DawnArc. Te escribo "
        "por aquí en cuanto la aprueben.",
        "RECHAZADA": "No pudimos aprobar tu alta. Envíala de nuevo para poder pedir.",
    }.get(status, "Antes de pedir tengo que darte de alta.")
    raise DomainError("CLIENTE_NO_VERIFICADO", detail, 403)


def submit(session: Session, telegram_user_id: str, form: RegistrationForm) -> None:
    status, _ = account(session, telegram_user_id)
    if status == "PENDIENTE":
        raise DomainError("ALTA_PENDIENTE", "Ya tienes un alta en revisión. Te queda poco.")
    if status == "VERIFICADO":
        raise DomainError("YA_VERIFICADO", "Tu cuenta ya está dada de alta: puedes pedir.")
    session.add(
        Registration(telegram_user_id=telegram_user_id, status=R.PENDIENTE, **form.model_dump())
    )


def _review(session: Session, registration_id: int, status: R, user: User) -> Registration:
    registration = session.get(Registration, registration_id)
    if registration is None:
        raise DomainError("NO_ENCONTRADO", "Esa alta no existe.", 404)
    # UPDATE condicionado: si dos personas revisan a la vez, solo gana una.
    result = session.execute(
        update(Registration)
        .where(Registration.id == registration_id, Registration.status == R.PENDIENTE)
        .values(status=status, reviewed_by=user.name, reviewed_at=utcnow())
    )
    if result.rowcount != 1:  # type: ignore[attr-defined]
        raise DomainError("ALTA_YA_REVISADA", "Esa alta ya está revisada.")
    session.refresh(registration)
    return registration


def approve(
    session: Session, registration_id: int, customer_id: int | None, user: User
) -> Registration:
    registration = _review(session, registration_id, R.APROBADA, user)
    if customer_id is None:
        if session.scalar(select(Customer.id).where(Customer.phone == registration.phone)):
            raise DomainError(
                "TELEFONO_EN_USO",
                "Ya hay un cliente con ese teléfono: asocia el alta a ese cliente.",
            )
        customer = Customer(
            name=registration.business_name, phone=registration.phone, city=registration.city
        )
    else:
        existing = session.get(Customer, customer_id)
        if existing is None:
            raise DomainError("CLIENTE_NO_EXISTE", "Ese cliente no existe.", 422)
        customer = existing
    customer.verified = True  # lo ha comprobado una persona
    registration.customer = customer
    _notify(
        session,
        registration,
        f"¡Listo! El alta de {customer.name} en DawnArc está aprobada: ya puedes hacer pedidos "
        "por aquí. Escríbeme lo que necesitas, por ejemplo «3 packs de agua y 2 cajas de cerveza "
        "rubia».",
    )
    return registration


def reject(session: Session, registration_id: int, reason: str, user: User) -> Registration:
    registration = _review(session, registration_id, R.RECHAZADA, user)
    registration.review_note = reason
    _notify(
        session,
        registration,
        f"No hemos podido aprobar tu alta en DawnArc: {reason}. Escríbeme y te paso la plantilla "
        "para enviarla corregida.",
    )
    return registration


def _notify(session: Session, registration: Registration, text: str) -> None:
    session.add(TelegramNotification(telegram_user_id=registration.telegram_user_id, text=text))
