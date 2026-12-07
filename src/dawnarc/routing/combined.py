"""Combinada: programación dinámica que decide, pasillo a pasillo, recorrerlo o volver.

El estado es el extremo en el que queda el operario: frontal (False) o trasero (True).
"""

from __future__ import annotations

from dawnarc.warehouse.geometry import WarehouseLayout

from .base import Aisles
from .types import Waypoint

FRONT, BACK = False, True
Plan = tuple[float, tuple[bool, ...]]  # coste vertical, "¿se recorre entero?" por pasillo


def path(layout: WarehouseLayout, aisles: Aisles) -> list[Waypoint]:
    length = layout.aisle_length
    best: dict[bool, Plan] = {FRONT: (0.0, ())}
    for ys in aisles.values():
        back_cost = {FRONT: 2 * ys[-1], BACK: 2 * (length - ys[0])}
        step: dict[bool, Plan] = {}
        # primero los retornos: así ganan los empates
        for state, (cost, plan) in sorted(best.items()):
            step[state] = (cost + back_cost[state], (*plan, False))
        for state, (cost, plan) in sorted(best.items()):
            end = not state
            if end not in step or cost + length < step[end][0] - 1e-9:
                step[end] = (cost + length, (*plan, True))
        best = step

    depot = Waypoint(layout.depot_x, 0)
    points = [depot]
    y = 0.0
    for (aisle, ys), traverse in zip(aisles.items(), best[FRONT][1], strict=True):
        x = layout.aisle_x(aisle)
        points.append(Waypoint(x, y))
        if traverse:
            y = length - y
            points.append(Waypoint(x, y))
        else:
            points += [Waypoint(x, ys[-1] if y == 0 else ys[0]), Waypoint(x, y)]
    return [*points, depot]
