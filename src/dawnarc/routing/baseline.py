"""Orden sin optimizar: los picks tal como vienen en el pedido."""

from __future__ import annotations

from collections.abc import Sequence

from dawnarc.warehouse.geometry import WarehouseLayout

from .types import PickPoint, Waypoint


def path(layout: WarehouseLayout, picks: Sequence[PickPoint]) -> list[Waypoint]:
    length = layout.aisle_length
    depot = Waypoint(layout.depot_x, 0)
    points = [depot]
    previous: PickPoint | None = None
    for p in picks:
        x = layout.aisle_x(p.aisle)
        if previous is None:
            points.append(Waypoint(x, 0))
        elif previous.aisle != p.aisle:
            cross = 0 if previous.y + p.y <= 2 * length - previous.y - p.y else length
            points += [Waypoint(layout.aisle_x(previous.aisle), cross), Waypoint(x, cross)]
        points.append(Waypoint(x, p.y))
        previous = p
    if previous is not None:
        points.append(Waypoint(layout.aisle_x(previous.aisle), 0))
    return [*points, depot]
