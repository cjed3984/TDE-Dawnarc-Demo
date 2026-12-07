"""API del panel para pedidos (prefijo /api). La rellena Pedidos."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["pedidos"])
