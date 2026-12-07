"""Servicio de pedidos. Contrato CLAUDE.md §7.1 (lo implementa Pedidos)."""

from __future__ import annotations

from sqlalchemy.orm import Session


def mark_prepared(session: Session, order_id: int, user_id: int) -> None:
    """Lo llama Almacén al completar la ruta: pedido → PREPARADO (en la misma transacción
    en la que Almacén descuenta el stock)."""
    raise NotImplementedError("Lo implementa Pedidos")


def mark_route_cancelled(session: Session, order_id: int, user_id: int) -> None:
    """Lo llama Almacén al anular la ruta activa: pedido EN_PREPARACION → CONFIRMADO,
    con su order_events. Recalcular NO lo llama (el pedido sigue EN_PREPARACION)."""
    raise NotImplementedError("Lo implementa Pedidos")
