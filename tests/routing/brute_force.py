"""Oráculo exacto por fuerza bruta. SOLO para las pruebas."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import permutations

from dawnarc.routing import PickPoint
from dawnarc.warehouse.geometry import WarehouseLayout, shortest_distance


def optimal_distance(layout: WarehouseLayout, picks: Sequence[PickPoint]) -> float:
    points = [(layout.depot_x, 0.0)] + [(layout.aisle_x(p.aisle), p.y) for p in picks]
    d = [[shortest_distance(layout, a, b) for b in points] for a in points]
    best = float("inf")
    for order in permutations(range(1, len(points))):
        total, here = 0.0, 0
        for there in order:
            total += d[here][there]
            here = there
        best = min(best, total + d[here][0])
    return best
