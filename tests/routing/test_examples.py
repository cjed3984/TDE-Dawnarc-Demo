from __future__ import annotations

import random
import time

import pytest

from dawnarc.routing import (
    HEURISTICS,
    PickPoint,
    Route,
    Waypoint,
    compare_heuristics,
    compute_baseline,
    compute_route,
    validate_route,
)
from dawnarc.warehouse.geometry import WarehouseLayout

LAYOUT = WarehouseLayout(3, 10, location_length=1.0, aisle_spacing=5.0)


def pick(location_id: int, aisle: int, position: int, side: str = "L") -> PickPoint:
    return PickPoint(location_id, aisle, position, side, LAYOUT.position_y(position))


PICKS = [pick(1, 0, 9), pick(2, 1, 8), pick(3, 2, 5)]


@pytest.mark.parametrize(
    ("heuristic", "distance"),
    [("return", 61), ("s_shape", 49), ("combined", 45), ("midpoint", 45), ("largest_gap", 45)],
)
def test_worked_example(heuristic: str, distance: float) -> None:
    route = compute_route(LAYOUT, PICKS, heuristic)
    assert route.distance == pytest.approx(distance, abs=1e-9)
    assert validate_route(LAYOUT, PICKS, route) == []


def test_worked_example_baseline() -> None:
    p1, p2, p3 = PICKS
    assert compute_baseline(LAYOUT, [p3, p1, p2]).distance == pytest.approx(53, abs=1e-9)
    assert compute_baseline(LAYOUT, PICKS).distance == pytest.approx(45, abs=1e-9)


@pytest.mark.parametrize(
    "picks",
    [
        [],
        [pick(1, 1, 4)],
        [pick(1, 1, 2), pick(2, 1, 9)],
        [pick(1, 0, 3)],
        [pick(1, 0, 1), pick(2, 2, 10)],
        [pick(2, 1, 5, "R"), pick(1, 1, 5, "L")],
    ],
    ids=["empty", "one", "one-aisle", "depot-aisle", "ends", "same-point"],
)
def test_edge_cases(picks: list[PickPoint]) -> None:
    routes = compare_heuristics(LAYOUT, picks)
    assert list(routes) == list(HEURISTICS)
    for route in [*routes.values(), compute_baseline(LAYOUT, picks)]:
        assert validate_route(LAYOUT, picks, route) == []
        assert sorted(route.visit_order) == sorted(p.location_id for p in picks)
    if not picks:
        assert routes["combined"].distance == 0


def test_same_point_ordered_by_location_id() -> None:
    picks = [pick(2, 1, 5, "R"), pick(1, 1, 5, "L")]
    assert compute_route(LAYOUT, picks, "return").visit_order == (1, 2)


def test_bad_input() -> None:
    with pytest.raises(ValueError, match="repetidas"):
        compute_route(LAYOUT, [pick(1, 0, 1), pick(1, 1, 2)], "combined")
    with pytest.raises(ValueError, match="fuera del plano"):
        compute_route(LAYOUT, [pick(1, 3, 1)], "combined")
    with pytest.raises(ValueError, match="desconocida"):
        compute_route(LAYOUT, PICKS, "magic")


def test_validate_route_detects_errors() -> None:
    bad = Route("x", (Waypoint(0, 0), Waypoint(5, 3)), (), 1.0)
    assert len(validate_route(LAYOUT, PICKS, bad)) == 6  # depósito, tramo, 3 picks, distancia


@pytest.mark.slow
def test_80_lines_under_100_ms() -> None:
    layout = WarehouseLayout(10, 30)
    cells = [(a, p, s) for a in range(10) for p in range(1, 31) for s in "LR"]
    picks = [
        PickPoint(i, a, p, s, layout.position_y(p))
        for i, (a, p, s) in enumerate(random.Random(42).sample(cells, 80))
    ]
    for heuristic in HEURISTICS:
        start = time.perf_counter()
        compute_route(layout, picks, heuristic)
        compute_baseline(layout, picks)
        assert time.perf_counter() - start < 0.1
