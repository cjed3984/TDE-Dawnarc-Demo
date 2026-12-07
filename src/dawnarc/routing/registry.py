"""Heurísticas disponibles. Para añadir una: escribir su `path` y apuntarla aquí."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from dawnarc.warehouse.geometry import WarehouseLayout

from . import combined, largest_gap, midpoint, return_, s_shape
from .base import Aisles, build_route, check_picks, group_by_aisle
from .types import PickPoint, Route, Waypoint

Heuristic = Callable[[WarehouseLayout, Sequence[PickPoint]], Route]


def _heuristic(name: str, path: Callable[[WarehouseLayout, Aisles], list[Waypoint]]) -> Heuristic:
    def run(layout: WarehouseLayout, picks: Sequence[PickPoint]) -> Route:
        check_picks(layout, picks)
        if not picks:
            return Route(name, (Waypoint(layout.depot_x, 0),), (), 0.0)
        return build_route(name, layout, picks, path(layout, group_by_aisle(picks)))

    return run


HEURISTICS: dict[str, Heuristic] = {
    name: _heuristic(name, path)
    for name, path in (
        ("s_shape", s_shape.path),
        ("return", return_.path),
        ("midpoint", midpoint.path),
        ("largest_gap", largest_gap.path),
        ("combined", combined.path),
    )
}
