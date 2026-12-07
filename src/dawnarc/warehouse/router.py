"""API de almacén (prefijo /api; rutas /api/warehouse/... y /api/heuristics). La rellena Almacén."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["almacén"])
