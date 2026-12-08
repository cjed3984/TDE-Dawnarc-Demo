"""Todas las tablas (CLAUDE.md §8). Cada módulo solo AÑADE columnas en su bloque y lo anota."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Enum,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dawnarc.db import Base, UTCDateTime, utcnow


def _enum(cls: type[StrEnum]) -> Enum:
    return Enum(cls, native_enum=False, length=24, validate_strings=True)


# --- Núcleo ---


class Role(StrEnum):
    GERENTE = "GERENTE"
    GESTOR_ALMACEN = "GESTOR_ALMACEN"
    ENCARGADO = "ENCARGADO"
    MOZO = "MOZO"
    VISITANTE = "VISITANTE"  # solo lectura: la cuenta de visita de Caddy entra siempre con este


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    role: Mapped[Role] = mapped_column(_enum(Role))


# --- Pedidos ---


class OrderStatus(StrEnum):
    PENDIENTE_REVISION = "PENDIENTE_REVISION"
    CONFIRMADO = "CONFIRMADO"
    EN_PREPARACION = "EN_PREPARACION"
    PREPARADO = "PREPARADO"
    EN_REPARTO = "EN_REPARTO"
    ENTREGADO = "ENTREGADO"
    CANCELADO = "CANCELADO"


class OrderSource(StrEnum):
    WHATSAPP = "WHATSAPP"
    TELEGRAM = "TELEGRAM"
    MANUAL = "MANUAL"


class RegistrationStatus(StrEnum):
    PENDIENTE = "PENDIENTE"
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(15), unique=True)
    city: Mapped[str] = mapped_column(String(80), default="Málaga")
    # False = lo dio de alta Hermes y nadie le ha confirmado un pedido todavía.
    verified: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(16), unique=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"))
    source: Mapped[OrderSource] = mapped_column(_enum(OrderSource))
    external_id: Mapped[str | None] = mapped_column(String(128), unique=True)
    raw_text: Mapped[str | None] = mapped_column(Text)
    status: Mapped[OrderStatus] = mapped_column(_enum(OrderStatus), index=True)
    review_reasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, index=True)

    customer: Mapped[Customer | None] = relationship()
    lines: Mapped[list[OrderLine]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderLine.id"
    )
    events: Mapped[list[OrderEvent]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderEvent.id"
    )


class OrderLine(Base):
    __tablename__ = "order_lines"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_lines_quantity"),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="ck_order_lines_confidence",
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"))
    product_text: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[int]
    confidence: Mapped[float | None] = mapped_column(Float)

    order: Mapped[Order] = relationship(back_populates="lines")
    product: Mapped[Product | None] = relationship()


class OrderEvent(Base):
    __tablename__ = "order_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    from_status: Mapped[OrderStatus | None] = mapped_column(_enum(OrderStatus))
    to_status: Mapped[OrderStatus] = mapped_column(_enum(OrderStatus))
    actor: Mapped[str] = mapped_column(String(80))  # "hermes", "sistema" o nombre de usuario
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    order: Mapped[Order] = relationship(back_populates="events")


class Registration(Base):
    """Alta de un cliente pedida por Telegram (contrato_hermes.md §7). Una persona la revisa; al
    aprobarla, esa cuenta de Telegram queda asociada a un cliente y ya puede hacer pedidos."""

    __tablename__ = "registrations"
    id: Mapped[int] = mapped_column(primary_key=True)
    # Lo pone el plugin de Hermes a partir de la sesión de Telegram, nunca el modelo.
    telegram_user_id: Mapped[str] = mapped_column(String(20), index=True)
    telegram_name: Mapped[str | None] = mapped_column(String(120))
    business_name: Mapped[str] = mapped_column(String(120))
    tax_id: Mapped[str] = mapped_column(String(20))  # CIF (ficticio en la demo)
    address: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(80))
    contact_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(15))
    status: Mapped[RegistrationStatus] = mapped_column(_enum(RegistrationStatus), index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"))  # al aprobar
    review_note: Mapped[str | None] = mapped_column(String(300))  # motivo del rechazo
    reviewed_by: Mapped[str | None] = mapped_column(String(80))  # nombre del usuario del panel
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    customer: Mapped[Customer | None] = relationship()


class TelegramNotification(Base):
    """Aviso para un cliente de Telegram (alta aprobada o rechazada). La app no tiene salida a
    internet: lo envía el plugin de Hermes, que los recoge y los marca como enviados."""

    __tablename__ = "telegram_notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_user_id: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)


# --- Almacén ---


class MovementReason(StrEnum):
    ENTRADA = "ENTRADA"
    SALIDA_PEDIDO = "SALIDA_PEDIDO"
    AJUSTE = "AJUSTE"


class RouteStatus(StrEnum):
    GENERADA = "GENERADA"
    EN_CURSO = "EN_CURSO"
    COMPLETADA = "COMPLETADA"
    ANULADA = "ANULADA"
    RECALCULADA = "RECALCULADA"


class StopStatus(StrEnum):
    PENDIENTE = "PENDIENTE"
    RECOGIDA = "RECOGIDA"


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("min_stock >= 0", name="ck_products_min_stock"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    unit: Mapped[str] = mapped_column(String(20))
    aliases: Mapped[list[str]] = mapped_column(JSON, default=list)
    min_stock: Mapped[int] = mapped_column(default=0)


class WarehouseLayoutRow(Base):
    """Fila del plano (la dataclass pura es `warehouse.geometry.WarehouseLayout`)."""

    __tablename__ = "warehouse_layout"
    id: Mapped[int] = mapped_column(primary_key=True)
    n_aisles: Mapped[int]
    positions_per_aisle: Mapped[int]
    location_length: Mapped[float]
    aisle_spacing: Mapped[float]
    depot_x: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Location(Base):
    __tablename__ = "locations"
    __table_args__ = (UniqueConstraint("aisle", "position", "side"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True)  # P03-014-L
    aisle: Mapped[int]  # 0-based
    position: Mapped[int]  # 1-based
    side: Mapped[str] = mapped_column(String(1))  # "L" | "R"
    capacity: Mapped[int] = mapped_column(default=200)


class Inventory(Base):
    __tablename__ = "inventory"
    __table_args__ = (
        UniqueConstraint("product_id", "location_id"),
        CheckConstraint("stock >= 0", name="ck_inventory_stock"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    stock: Mapped[int] = mapped_column(default=0)

    product: Mapped[Product] = relationship()
    location: Mapped[Location] = relationship()


class StockMovement(Base):
    __tablename__ = "stock_movements"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"))
    quantity: Mapped[int]  # positivo entra, negativo sale
    reason: Mapped[MovementReason] = mapped_column(_enum(MovementReason))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(String(200))  # `note?` del POST de movimientos
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class PickingRoute(Base):
    __tablename__ = "picking_routes"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    layout_id: Mapped[int] = mapped_column(ForeignKey("warehouse_layout.id"))
    heuristic: Mapped[str] = mapped_column(String(20))
    status: Mapped[RouteStatus] = mapped_column(_enum(RouteStatus), index=True)
    distance: Mapped[float]
    baseline_distance: Mapped[float]
    improvement_pct: Mapped[float]
    waypoints: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    shortages: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    assigned_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    replaces_route_id: Mapped[int | None] = mapped_column(ForeignKey("picking_routes.id"))
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    stops: Mapped[list[PickingRouteStop]] = relationship(
        back_populates="route", cascade="all, delete-orphan", order_by="PickingRouteStop.seq"
    )


class PickingRouteStop(Base):
    __tablename__ = "picking_route_stops"
    __table_args__ = (UniqueConstraint("route_id", "seq"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("picking_routes.id"), index=True)
    seq: Mapped[int]  # desde 1
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    status: Mapped[StopStatus] = mapped_column(_enum(StopStatus), default=StopStatus.PENDIENTE)
    confirmed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    confirmed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    route: Mapped[PickingRoute] = relationship(back_populates="stops")
    location: Mapped[Location] = relationship()
