"""Forma de S: recorrer enteros los pasillos con picks, en zigzag."""

from __future__ import annotations

from dawnarc.warehouse.geometry import WarehouseLayout

from .base import Aisles
from .types import Waypoint


def path(layout: WarehouseLayout, aisles: Aisles) -> list[Waypoint]:
    depot = Waypoint(layout.depot_x, 0)
    *full, last = aisles
    points = [depot]
    y = 0.0
    for aisle in full:
        x = layout.aisle_x(aisle)
        other = layout.aisle_length - y
        points += [Waypoint(x, y), Waypoint(x, other)]
        y = other
    x = layout.aisle_x(last)
    points.append(Waypoint(x, y))
    if y == 0:
        points.append(Waypoint(x, aisles[last][-1]))
    return [*points, Waypoint(x, 0), depot]
