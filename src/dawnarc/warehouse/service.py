"""Servicio de almacén. Contrato CLAUDE.md §7.1 (lo implementa Almacén)."""

from __future__ import annotations

from sqlalchemy.orm import Session


def check_availability(session: Session, lines: list[tuple[int, int]]) -> dict[int, int]:
    """Recibe [(product_id, quantity)] y devuelve {product_id: unidades_disponibles}."""
    raise NotImplementedError("Lo implementa Almacén")


def create_picking_route(
    session: Session,
    order_id: int,
    user_id: int,
    heuristic: str | None = None,
    assigned_user_id: int | None = None,
) -> int:
    """Genera y guarda la ruta del pedido (estado del pedido → EN_PREPARACION). Devuelve route_id.
    Lanza DomainError('PEDIDO_NO_CONFIRMADO') si el pedido no está CONFIRMADO."""
    raise NotImplementedError("Lo implementa Almacén")
