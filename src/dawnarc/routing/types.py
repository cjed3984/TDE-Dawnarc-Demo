"""Tipos del módulo de rutas."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PickPoint:
    """Una ubicación a visitar (una por ubicación, no por línea)."""

    location_id: int
    aisle: int  # desde 0
    position: int  # desde 1
    side: str  # "L" | "R"
    y: float  # layout.position_y(position)


@dataclass(frozen=True)
class Waypoint:
    x: float
    y: float


@dataclass(frozen=True)
class Route:
    heuristic: str
    waypoints: tuple[Waypoint, ...]  # empieza y termina en el depósito
    visit_order: tuple[int, ...]  # location_id en orden de primera visita
    distance: float  # metros, sin redondear
