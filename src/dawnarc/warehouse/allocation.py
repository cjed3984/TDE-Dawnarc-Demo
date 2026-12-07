"""Elegir de qué ubicación sale cada línea y detectar faltantes (función pura)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .geometry import WarehouseLayout, shortest_distance


@dataclass(frozen=True)
class LineRequest:
    line_id: int
    product_id: int
    quantity: int


@dataclass(frozen=True)
class StockEntry:
    location_id: int
    product_id: int
    stock: int


@dataclass(frozen=True)
class Allocation:
    line_id: int
    location_id: int
    quantity: int


@dataclass(frozen=True)
class Shortage:
    line_id: int
    product_id: int
    requested: int
    available: int


def allocate(
    lines: Sequence[LineRequest],
    stock: Sequence[StockEntry],
    layout: WarehouseLayout,
    locations: Mapping[int, tuple[int, int]],  # location_id -> (pasillo, posición)
) -> tuple[list[Allocation], list[Shortage]]:
    """Sin picking parcial: si el total no alcanza, la línea entera es faltante."""

    def nearness(location_id: int) -> tuple[float, int]:
        aisle, position = locations[location_id]
        point = (layout.aisle_x(aisle), layout.position_y(position))
        return shortest_distance(layout, (layout.depot_x, 0), point), location_id

    left: dict[int, dict[int, int]] = {}  # producto -> ubicación -> stock libre
    for entry in stock:
        left.setdefault(entry.product_id, {})[entry.location_id] = entry.stock

    allocations: list[Allocation] = []
    shortages: list[Shortage] = []
    for line in lines:
        places = left.get(line.product_id, {})
        total = sum(places.values())
        if total < line.quantity:
            shortages.append(Shortage(line.line_id, line.product_id, line.quantity, total))
            continue
        ordered = sorted((loc for loc, units in places.items() if units > 0), key=nearness)
        single = next((loc for loc in ordered if places[loc] >= line.quantity), None)
        pending = line.quantity
        for location_id in [single] if single is not None else ordered:
            taken = min(pending, places[location_id])
            places[location_id] -= taken
            allocations.append(Allocation(line.line_id, location_id, taken))
            pending -= taken
            if not pending:
                break
    return allocations, shortages
