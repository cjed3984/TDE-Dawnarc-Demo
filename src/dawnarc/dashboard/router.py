"""KPIs del resumen (GET /api/dashboard)."""

from __future__ import annotations

from datetime import timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from dawnarc.auth import require
from dawnarc.db import get_session, utcnow
from dawnarc.models import (
    Inventory,
    Order,
    OrderEvent,
    OrderStatus,
    PickingRoute,
    Product,
    RouteStatus,
)

router = APIRouter(prefix="/api/dashboard", tags=["resumen"])


@router.get("", dependencies=[Depends(require("orders.view"))])
def dashboard(session: Annotated[Session, Depends(get_session)]) -> dict[str, Any]:
    # DECISIÓN: «hoy» = día en UTC.
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today = (Order.created_at >= start, Order.created_at < start + timedelta(days=1))
    counts = dict(
        session.execute(
            select(Order.status, func.count()).where(*today).group_by(Order.status)
        ).all()
    )
    total = sum(counts.values())
    auto = session.scalar(
        select(func.count(func.distinct(Order.id)))
        .join(OrderEvent)
        .where(
            *today,
            OrderEvent.actor == "sistema",
            OrderEvent.to_status == OrderStatus.CONFIRMADO,
        )
    )
    in_review = session.scalar(
        select(func.count()).where(Order.status == OrderStatus.PENDIENTE_REVISION)
    )
    saved = session.scalar(
        select(func.sum(PickingRoute.baseline_distance - PickingRoute.distance)).where(
            PickingRoute.status == RouteStatus.COMPLETADA
        )
    )
    stock = func.coalesce(func.sum(Inventory.stock), 0)
    low = session.execute(
        select(Product.id, Product.code, Product.name, Product.min_stock, stock.label("stock"))
        .outerjoin(Inventory, Inventory.product_id == Product.id)
        .group_by(Product.id)
        .having(stock < Product.min_stock)
        .order_by(stock * 1.0 / Product.min_stock, Product.code)
    ).all()
    return {
        "orders_today": total,
        # DECISIÓN: el % es sobre todos los pedidos creados hoy (también los manuales).
        "orders_today_by_status": {s.value: counts.get(s, 0) for s in OrderStatus},
        "auto_confirmed_pct": round(100 * (auto or 0) / total) if total else None,
        "in_review": in_review,
        "saved_meters": round(saved or 0, 1),
        "below_min_count": len(low),
        "below_min": [row._asdict() for row in low[:5]],
    }
