"""KPIs del resumen (GET /api/dashboard). La rellena Pedidos."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/dashboard", tags=["resumen"])
