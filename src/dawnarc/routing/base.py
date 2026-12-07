"""Utilidades comunes a las heurísticas."""

from __future__ import annotations

from collections.abc import Sequence

from dawnarc.warehouse.geometry import WarehouseLayout

from .types import PickPoint, Route, Waypoint

# pasillo -> alturas y de sus picks, ordenadas; pasillos de izquierda a derecha
Aisles = dict[int, list[float]]


def check_picks(layout: WarehouseLayout, picks: Sequence[PickPoint]) -> None:
    layout.validate()
    if len({p.location_id for p in picks}) != len(picks):
        raise ValueError("Hay ubicaciones repetidas en la lista de recogida.")
    for p in picks:
        if not (0 <= p.aisle < layout.n_aisles and 0 < p.y < layout.aisle_length):
            raise ValueError(f"La ubicación {p.location_id} está fuera del plano.")


def group_by_aisle(picks: Sequence[PickPoint]) -> Aisles:
    aisles: Aisles = {}
    for p in sorted(picks, key=lambda p: (p.aisle, p.y)):
        aisles.setdefault(p.aisle, []).append(p.y)
    return aisles


def assign_visit_order(
    layout: WarehouseLayout, waypoints: Sequence[Waypoint], picks: Sequence[PickPoint]
) -> tuple[int, ...]:
    """location_id en el orden en que la ruta cubre cada pick por primera vez."""
    pending = sorted(picks, key=lambda p: p.location_id)
    order: list[int] = []
    for a, b in zip(waypoints, waypoints[1:], strict=False):
        if a.x != b.x:
            continue  # los picks nunca están en los transversales
        low, high = min(a.y, b.y), max(a.y, b.y)
        covered = [p for p in pending if layout.aisle_x(p.aisle) == a.x and low <= p.y <= high]
        covered.sort(key=lambda p: (abs(p.y - a.y), p.location_id))
        order += [p.location_id for p in covered]
        pending = [p for p in pending if p not in covered]
    if pending:
        raise RuntimeError(f"La ruta no visita las ubicaciones {[p.location_id for p in pending]}.")
    return tuple(order)


def path_length(waypoints: Sequence[Waypoint]) -> float:
    return sum(
        abs(a.x - b.x) + abs(a.y - b.y) for a, b in zip(waypoints, waypoints[1:], strict=False)
    )


def build_route(
    name: str,
    layout: WarehouseLayout,
    picks: Sequence[PickPoint],
    waypoints: Sequence[Waypoint],
) -> Route:
    clean = [w for i, w in enumerate(waypoints) if i == 0 or w != waypoints[i - 1]]
    return Route(
        name, tuple(clean), assign_visit_order(layout, clean, picks), float(path_length(clean))
    )
