"""Mayor espacio: cada pasillo se corta en su mayor hueco sin picks."""

from __future__ import annotations

from dawnarc.warehouse.geometry import WarehouseLayout

from . import two_sided
from .base import Aisles
from .types import Waypoint


def _split(length: float, ys: list[float]) -> float:
    edges = [0.0, *ys, length]
    gaps = [b - a for a, b in zip(edges, edges[1:], strict=False)]
    biggest = max(gaps)
    # empate -> primer hueco; la tolerancia evita que decida el redondeo de los float
    return edges[next(j for j, gap in enumerate(gaps) if gap >= biggest - 1e-9)]


def path(layout: WarehouseLayout, aisles: Aisles) -> list[Waypoint]:
    splits = {a: _split(layout.aisle_length, ys) for a, ys in aisles.items()}
    return two_sided.path(layout, aisles, splits)
