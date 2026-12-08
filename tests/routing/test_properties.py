from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from dawnarc.routing import (
    PickPoint,
    Waypoint,
    compare_heuristics,
    compute_baseline,
    validate_route,
)
from dawnarc.warehouse.geometry import WarehouseLayout
from tests.routing.brute_force import optimal_distance


@st.composite
def scenarios(draw: st.DrawFn, max_picks: int = 30) -> tuple[WarehouseLayout, list[PickPoint]]:
    n_aisles = draw(st.integers(1, 8))
    positions = draw(st.integers(1, 15))
    spacing = draw(st.sampled_from([2.5, 3.0, 5.0]))
    layout = WarehouseLayout(
        n_aisles,
        positions,
        location_length=draw(st.sampled_from([0.7, 1.0, 1.2])),
        aisle_spacing=spacing,
        depot_x=draw(st.floats(0, (n_aisles - 1) * spacing)),
    )
    cell = st.tuples(st.integers(0, n_aisles - 1), st.integers(1, positions), st.sampled_from("LR"))
    cells = draw(st.lists(cell, unique=True, max_size=max_picks))
    return layout, [
        PickPoint(i, a, p, s, layout.position_y(p)) for i, (a, p, s) in enumerate(cells)
    ]


@given(scenarios())
def test_routes_are_valid_and_complete(scenario: tuple[WarehouseLayout, list[PickPoint]]) -> None:
    layout, picks = scenario
    depot = Waypoint(layout.depot_x, 0)
    routes = compare_heuristics(layout, picks)
    for route in [*routes.values(), compute_baseline(layout, picks)]:
        assert validate_route(layout, picks, route) == []  # propiedad 1
        assert route.waypoints[0] == route.waypoints[-1] == depot  # 2
        assert sorted(route.visit_order) == [p.location_id for p in picks]  # 3
    best_simple = min(routes["s_shape"].distance, routes["return"].distance)
    assert routes["combined"].distance <= best_simple + 1e-6  # 4


@settings(max_examples=60, deadline=None)
@given(scenarios(max_picks=7))
def test_never_better_than_optimum(scenario: tuple[WarehouseLayout, list[PickPoint]]) -> None:
    layout, picks = scenario
    optimum = optimal_distance(layout, picks)
    routes = compare_heuristics(layout, picks)
    for route in [*routes.values(), compute_baseline(layout, picks)]:
        assert route.distance >= optimum - 1e-6  # 5 y 7


@given(scenarios(), st.randoms())
def test_deterministic(scenario: tuple[WarehouseLayout, list[PickPoint]], rnd) -> None:
    layout, picks = scenario
    shuffled = rnd.sample(picks, len(picks))
    assert compare_heuristics(layout, picks) == compare_heuristics(layout, shuffled)  # 6


@given(scenarios())
def test_best_is_the_shortest(scenario: tuple[WarehouseLayout, list[PickPoint]]) -> None:
    layout, picks = scenario
    routes = compare_heuristics(layout, picks)
    best = routes.pop("best")
    assert all(best.distance <= r.distance + 1e-6 for r in routes.values())
    # empate: gana la primera del registro, y el resultado dice cuál es
    first = next(k for k, r in routes.items() if r.distance <= best.distance + 1e-6)
    assert best == routes[first]
