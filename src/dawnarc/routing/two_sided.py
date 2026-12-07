"""Base de punto medio y mayor espacio: cada pasillo se ataca desde sus dos extremos.

`splits[pasillo]` es el corte: los picks con y <= corte se recogen desde el frontal
y el resto desde el trasero. El primer y el último pasillo se recorren enteros.
"""

from __future__ import annotations

from dawnarc.warehouse.geometry import WarehouseLayout

from . import return_
from .base import Aisles
from .types import Waypoint


def path(layout: WarehouseLayout, aisles: Aisles, splits: dict[int, float]) -> list[Waypoint]:
    order = list(aisles)
    if len(order) == 1 or not any(y > splits[a] for a in order for y in aisles[a]):
        return return_.path(layout, aisles)
    length = layout.aisle_length
    depot = Waypoint(layout.depot_x, 0)
    first_x, last_x = layout.aisle_x(order[0]), layout.aisle_x(order[-1])

    points = [depot]
    for a in order[1:-1]:  # pasada frontal
        front = [y for y in aisles[a] if y <= splits[a]]
        if front:
            x = layout.aisle_x(a)
            points += [Waypoint(x, 0), Waypoint(x, max(front)), Waypoint(x, 0)]
    points += [Waypoint(last_x, 0), Waypoint(last_x, length)]
    for a in reversed(order[1:-1]):  # pasada trasera
        back = [y for y in aisles[a] if y > splits[a]]
        if back:
            x = layout.aisle_x(a)
            points += [Waypoint(x, length), Waypoint(x, min(back)), Waypoint(x, length)]
    return [*points, Waypoint(first_x, length), Waypoint(first_x, 0), depot]
