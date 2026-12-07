"""Rutas de picking con heurísticas clásicas (solo biblioteca estándar)."""

from __future__ import annotations

from collections.abc import Sequence

from dawnarc.warehouse.geometry import WarehouseLayout

from . import baseline
from .base import build_route, check_picks
from .registry import HEURISTICS
from .types import PickPoint, Route, Waypoint
from .validation import validate_route

__all__ = [
    "HEURISTICS",
    "PickPoint",
    "Route",
    "Waypoint",
    "compare_heuristics",
    "compute_baseline",
    "compute_route",
    "validate_route",
]


def compute_route(layout: WarehouseLayout, picks: Sequence[PickPoint], heuristic: str) -> Route:
    if heuristic not in HEURISTICS:
        raise ValueError(f"Heurística desconocida: {heuristic}")
    return HEURISTICS[heuristic](layout, picks)


def compute_baseline(layout: WarehouseLayout, picks_in_order: Sequence[PickPoint]) -> Route:
    """Orden sin optimizar: se respeta el orden de las líneas del pedido."""
    check_picks(layout, picks_in_order)
    return build_route("baseline", layout, picks_in_order, baseline.path(layout, picks_in_order))


def compare_heuristics(
    layout: WarehouseLayout,
    picks: Sequence[PickPoint],
    heuristics: Sequence[str] | None = None,
) -> dict[str, Route]:
    keys = HEURISTICS if heuristics is None else heuristics
    return {key: compute_route(layout, picks, key) for key in keys}
