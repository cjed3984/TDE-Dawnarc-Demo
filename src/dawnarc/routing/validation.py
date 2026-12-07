"""Comprobación independiente de que una ruta se puede caminar y recoge todo."""

from __future__ import annotations

from collections.abc import Sequence

from dawnarc.warehouse.geometry import WarehouseLayout

from .base import path_length
from .types import PickPoint, Route, Waypoint

_EPS = 1e-6


def validate_route(layout: WarehouseLayout, picks: Sequence[PickPoint], route: Route) -> list[str]:
    """Devuelve la lista de errores (vacía si la ruta es válida)."""
    errors: list[str] = []
    points = route.waypoints
    depot = Waypoint(layout.depot_x, 0)
    if not points or points[0] != depot or points[-1] != depot:
        errors.append("La ruta no empieza y termina en el depósito.")
    length = layout.aisle_length
    aisle_xs = [layout.aisle_x(i) for i in range(layout.n_aisles)]
    segments = list(zip(points, points[1:], strict=False))
    for a, b in segments:
        vertical = (
            a.x == b.x and a.x in aisle_xs and all(-_EPS <= w.y <= length + _EPS for w in (a, b))
        )
        horizontal = (
            a.y == b.y
            and (abs(a.y) < _EPS or abs(a.y - length) < _EPS)
            and all(-_EPS <= w.x <= aisle_xs[-1] + _EPS for w in (a, b))
        )
        if not (vertical or horizontal):
            errors.append(f"Tramo imposible: {a} -> {b}.")
    for p in picks:
        x = layout.aisle_x(p.aisle)
        if not any(a.x == b.x == x and min(a.y, b.y) <= p.y <= max(a.y, b.y) for a, b in segments):
            errors.append(f"La ubicación {p.location_id} no se visita.")
    if abs(route.distance - path_length(points)) > _EPS:
        errors.append("La distancia no coincide con la suma de los tramos.")
    return errors
