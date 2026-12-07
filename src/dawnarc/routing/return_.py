"""Retorno: entrar en cada pasillo desde el frontal y volver por el mismo sitio."""

from __future__ import annotations

from dawnarc.warehouse.geometry import WarehouseLayout

from .base import Aisles
from .types import Waypoint


def path(layout: WarehouseLayout, aisles: Aisles) -> list[Waypoint]:
    depot = Waypoint(layout.depot_x, 0)
    points = [depot]
    for aisle, ys in aisles.items():
        x = layout.aisle_x(aisle)
        points += [Waypoint(x, 0), Waypoint(x, ys[-1]), Waypoint(x, 0)]
    return [*points, depot]
