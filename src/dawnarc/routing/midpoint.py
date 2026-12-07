"""Punto medio: cada pasillo se corta por la mitad."""

from __future__ import annotations

from dawnarc.warehouse.geometry import WarehouseLayout

from . import two_sided
from .base import Aisles
from .types import Waypoint


def path(layout: WarehouseLayout, aisles: Aisles) -> list[Waypoint]:
    return two_sided.path(layout, aisles, dict.fromkeys(aisles, layout.aisle_length / 2))
