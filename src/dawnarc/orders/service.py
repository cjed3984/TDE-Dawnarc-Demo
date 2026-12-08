"""Servicio de pedidos: alta, revisión, estados (CLAUDE.md §8) y contrato §7.1.

Ninguna función hace commit: lo hace quien llama.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from dawnarc.config import settings
from dawnarc.db import utcnow
from dawnarc.errors import DomainError
from dawnarc.models import (
    Customer,
    Order,
    OrderEvent,
    OrderLine,
    OrderSource,
    OrderStatus,
    Product,
    User,
)
from dawnarc.orders.matching import match_product
from dawnarc.orders.schemas import IntegrationOrder, ManualOrder, PanelLine, TelegramOrder
from dawnarc.warehouse import service as warehouse

S = OrderStatus
LABELS = {
    S.PENDIENTE_REVISION: "En revisión",
    S.CONFIRMADO: "Confirmado",
    S.EN_PREPARACION: "Preparándose en el almacén",
    S.PREPARADO: "Preparado, pendiente de salir",
    S.EN_REPARTO: "En reparto",
    S.ENTREGADO: "Entregado",
    S.CANCELADO: "Cancelado",
}
# Transiciones que se pueden pedir desde el panel. Las de almacén (→ EN_PREPARACION,
# → PREPARADO, anular ruta) solo las hacen create_picking_route y las funciones de §7.1.
PANEL_TRANSITIONS = {
    S.PENDIENTE_REVISION: {S.CONFIRMADO, S.CANCELADO},
    S.CONFIRMADO: {S.CANCELADO},
    S.PREPARADO: {S.EN_REPARTO},
    S.EN_REPARTO: {S.ENTREGADO},
}


def get_order(session: Session, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise DomainError("NO_ENCONTRADO", "El pedido no existe.", 404)
    return order


def _not_allowed(order: Order, to: OrderStatus) -> DomainError:
    return DomainError(
        "TRANSICION_NO_PERMITIDA",
        f"El pedido {order.reference} está en «{LABELS[order.status]}» "
        f"y no puede pasar a «{LABELS[to]}».",
    )


def _move(order: Order, to: OrderStatus, actor: str, note: str | None = None) -> None:
    now = utcnow()
    order.events.append(
        OrderEvent(from_status=order.status, to_status=to, actor=actor, note=note, created_at=now)
    )
    order.status = to
    order.updated_at = now


def stock_for(session: Session, lines: list[OrderLine]) -> dict[int, int]:
    """Unidades disponibles de los productos reconocidos de esas líneas."""
    wanted = _totals(lines)
    return warehouse.check_availability(session, list(wanted.items())) if wanted else {}


def _totals(lines: list[OrderLine]) -> dict[int, int]:
    totals: dict[int, int] = {}
    for line in lines:
        if line.product_id is not None:
            totals[line.product_id] = totals.get(line.product_id, 0) + line.quantity
    return totals


def _promised(session: Session, lines: list[OrderLine]) -> dict[int, int]:
    """Unidades ya prometidas a OTROS pedidos confirmados que aún no tienen ruta (los que
    están en preparación ya las reservan con su ruta, y check_availability las descuenta)."""
    own = [ln.order_id for ln in lines if ln.order_id is not None]
    rows = session.execute(
        select(OrderLine.product_id, func.sum(OrderLine.quantity))
        .join(Order)
        .where(
            Order.status == S.CONFIRMADO,
            Order.id.not_in(own),
            OrderLine.product_id.in_(_totals(lines)),
        )
        .group_by(OrderLine.product_id)
    )
    return {product_id: int(total) for product_id, total in rows}


def _line_problems(session: Session, lines: list[OrderLine]) -> list[str]:
    """Productos sin reconocer y falta de stock libre (sumando las líneas del mismo producto)."""
    problems = [f'No reconozco "{ln.product_text}"' for ln in lines if ln.product_id is None]
    available = stock_for(session, lines)
    promised = _promised(session, lines)
    for product_id, quantity in _totals(lines).items():
        have = max(0, available.get(product_id, 0) - promised.get(product_id, 0))
        if have < quantity:
            product = session.get_one(Product, product_id)
            problems.append(f"De {product.name} solo hay {have} ({product.unit}) y pide {quantity}")
    return problems


def _review_reasons(session: Session, order: Order, needs_review: bool) -> list[str]:
    reasons = _line_problems(session, order.lines)
    reasons += [
        f'No tengo claro que "{ln.product_text}" sea {session.get_one(Product, ln.product_id).name}'
        for ln in order.lines
        if ln.product_id is not None and (ln.confidence or 0) < 0.9
    ]
    if order.customer is not None and not order.customer.verified:
        reasons.append("Cliente nuevo: no tenemos su teléfono dado de alta")
    if needs_review:
        reasons.append("El asistente pide que lo revise una persona")
    return reasons


def _new_order(session: Session, actor: str, note: str, **fields: object) -> Order:
    # shortcut: referencia = último id + 1; dos altas simultáneas chocan en el único (la
    # integración reintenta una vez). Con más tráfico, secuencia propia.
    number = (session.scalar(select(func.max(Order.id))) or 0) + 1
    now = utcnow()
    order = Order(
        reference=f"PED-{number:04d}",
        status=S.PENDIENTE_REVISION,
        review_reasons=[],
        created_at=now,
        updated_at=now,
        **fields,
    )
    order.events.append(
        OrderEvent(to_status=S.PENDIENTE_REVISION, actor=actor, note=note, created_at=now)
    )
    session.add(order)
    return order


def create_integration_order(
    session: Session,
    data: IntegrationOrder | TelegramOrder,
    external_id: str,
    customer: Customer | None = None,
) -> tuple[Order, bool]:
    """Devuelve (pedido, creado). Idempotente por external_id. Con `customer` es un pedido de
    Telegram (cuenta ya verificada); sin él, se busca por el teléfono."""
    existing = session.scalar(select(Order).where(Order.external_id == external_id))
    if existing is not None:
        return existing, False

    source = OrderSource.TELEGRAM
    if isinstance(data, IntegrationOrder):
        source = OrderSource.WHATSAPP
        customer = session.scalar(select(Customer).where(Customer.phone == data.customer_phone))
        if customer is None:
            customer = Customer(
                name=data.customer_name or "Cliente nuevo",
                phone=data.customer_phone,
                verified=False,
            )

    products = session.scalars(select(Product).order_by(Product.id)).all()
    by_code = {p.code: p for p in products}
    catalog = [(p.id, [p.name, *p.aliases]) for p in products]

    order = _new_order(
        session,
        "hermes",
        "Recibido por Hermes",
        customer=customer,
        source=source,
        external_id=external_id,
        raw_text=data.raw_text,
    )
    for item in data.lines:
        product_id: int | None = None
        confidence = item.confidence
        if item.product_code:
            # Un código que no existe queda sin reconocer: el pedido no se pierde.
            if product := by_code.get(item.product_code):
                product_id = product.id
                confidence = 1.0 if confidence is None else confidence
        elif match := match_product(item.product_text, catalog):
            product_id, confidence = match
        order.lines.append(
            OrderLine(
                product_id=product_id,
                product_text=item.product_text,
                quantity=item.quantity,
                confidence=confidence,
            )
        )
    session.flush()

    order.review_reasons = _review_reasons(session, order, data.needs_review)
    if settings.auto_confirm and not order.review_reasons:
        _move(order, S.CONFIRMADO, "sistema", "Confirmado automáticamente")
    return order, True


def _panel_lines(session: Session, lines: list[PanelLine]) -> list[OrderLine]:
    result = []
    for item in lines:
        product = session.get(Product, item.product_id)
        if product is None:
            raise DomainError("PRODUCTO_NO_EXISTE", "Ese producto no existe.", 422)
        result.append(
            OrderLine(
                product_id=product.id,
                product_text=product.name,
                quantity=item.quantity,
                confidence=1.0,
            )
        )
    return result


def create_manual_order(session: Session, data: ManualOrder, user: User) -> Order:
    """Pedido tecleado en el panel: entra en revisión hasta que alguien lo confirma."""
    customer = session.get(Customer, data.customer_id)
    if customer is None:
        raise DomainError("CLIENTE_NO_EXISTE", "Ese cliente no existe.", 422)
    order = _new_order(
        session, user.name, "Creado en el panel", customer=customer, source=OrderSource.MANUAL
    )
    order.lines = _panel_lines(session, data.lines)
    session.flush()
    order.review_reasons = _line_problems(session, order.lines)
    return order


def replace_lines(session: Session, order_id: int, lines: list[PanelLine]) -> Order:
    order = get_order(session, order_id)
    if order.status is not S.PENDIENTE_REVISION:
        raise DomainError(
            "PEDIDO_NO_EDITABLE", "Solo se pueden cambiar las líneas de un pedido en revisión."
        )
    # Las líneas que no cambian de producto conservan el texto original del cliente.
    texts = {ln.product_id: ln.product_text for ln in order.lines if ln.product_id is not None}
    new_lines = _panel_lines(session, lines)
    for line in new_lines:
        line.product_text = texts.get(line.product_id, line.product_text)
    order.lines = new_lines
    session.flush()
    order.review_reasons = _line_problems(session, order.lines)
    order.updated_at = utcnow()
    return order


def change_status(
    session: Session, order_id: int, to: OrderStatus, user: User, note: str | None = None
) -> Order:
    order = get_order(session, order_id)
    if to not in PANEL_TRANSITIONS.get(order.status, set()):
        raise _not_allowed(order, to)
    if to is S.CONFIRMADO:
        if problems := _line_problems(session, order.lines):
            raise DomainError("PEDIDO_CON_PROBLEMAS", ". ".join(problems) + ".")
        order.review_reasons = []
        if order.customer is not None:
            order.customer.verified = True
    _move(order, to, user.name, note or None)
    return order


def mark_prepared(session: Session, order_id: int, user_id: int) -> None:
    """Lo llama Almacén al completar la ruta: pedido → PREPARADO (en la misma transacción
    en la que Almacén descuenta el stock)."""
    order = get_order(session, order_id)
    if order.status is not S.EN_PREPARACION:
        raise _not_allowed(order, S.PREPARADO)
    _move(order, S.PREPARADO, session.get_one(User, user_id).name, "Ruta de picking completada")


def mark_route_cancelled(session: Session, order_id: int, user_id: int) -> None:
    """Lo llama Almacén al anular la ruta activa: pedido EN_PREPARACION → CONFIRMADO,
    con su order_events. Recalcular NO lo llama (el pedido sigue EN_PREPARACION)."""
    order = get_order(session, order_id)
    if order.status is not S.EN_PREPARACION:
        raise _not_allowed(order, S.CONFIRMADO)
    _move(order, S.CONFIRMADO, session.get_one(User, user_id).name, "Ruta anulada")


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]


def new_order_message(order: Order) -> str:
    if order.status is S.CONFIRMADO:
        items = _join([f"{ln.quantity} × {ln.product.name}" for ln in order.lines if ln.product])
        return (
            f"¡Hecho! Tu pedido {order.reference} está confirmado: {items}. "
            "Te avisamos cuando salga."
        )
    if order.status is not S.PENDIENTE_REVISION:  # reintento de un pedido ya avanzado
        return status_message(order)
    unknown = [f'"{ln.product_text}"' for ln in order.lines if ln.product_id is None]
    why = f" porque no tengo claro {_join(unknown)}" if unknown else ""
    return (
        f"Recibido, tu pedido {order.reference} lo revisa ahora una persona del equipo{why}. "
        "En breve te confirmamos."
    )


def status_message(order: Order) -> str:
    text = {
        S.PENDIENTE_REVISION: "lo está revisando una persona del equipo",
        S.CONFIRMADO: "está confirmado",
        S.EN_PREPARACION: "se está preparando ahora mismo en el almacén",
        S.PREPARADO: "está preparado, pendiente de salir",
        S.EN_REPARTO: "está en reparto",
        S.ENTREGADO: "ya está entregado",
        S.CANCELADO: "está cancelado",
    }[order.status]
    return f"Tu pedido {order.reference} {text}."
