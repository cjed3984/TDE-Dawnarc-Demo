from __future__ import annotations

import heapq
from itertools import pairwise

import pytest

from dawnarc.warehouse.geometry import WarehouseLayout, shortest_distance

Point = tuple[float, float]


def _graph(layout: WarehouseLayout) -> dict[Point, dict[Point, float]]:
    length = layout.aisle_length
    xs = [layout.aisle_x(i) for i in range(layout.n_aisles)]
    lines = [
        [(x, 0.0)]
        + [(x, layout.position_y(p)) for p in range(1, layout.positions_per_aisle + 1)]
        + [(x, length)]
        for x in xs
    ]
    lines.append([(x, 0.0) for x in sorted({*xs, layout.depot_x})])
    lines.append([(x, length) for x in xs])
    graph: dict[Point, dict[Point, float]] = {}
    for line in lines:
        for a, b in pairwise(line):
            d = abs(a[0] - b[0]) + abs(a[1] - b[1])
            graph.setdefault(a, {})[b] = d
            graph.setdefault(b, {})[a] = d
    return graph


def _dijkstra(graph: dict[Point, dict[Point, float]], source: Point) -> dict[Point, float]:
    best = {source: 0.0}
    queue = [(0.0, source)]
    while queue:
        d, node = heapq.heappop(queue)
        for other, weight in graph[node].items():
            if d + weight < best.get(other, float("inf")):
                best[other] = d + weight
                heapq.heappush(queue, (d + weight, other))
    return best


@pytest.mark.parametrize(
    "layout",
    [WarehouseLayout(3, 4), WarehouseLayout(5, 6, depot_x=7.0)],
    ids=["3x4", "5x6-depot-between"],
)
def test_matches_dijkstra(layout: WarehouseLayout) -> None:
    layout.validate()
    walkable = {(layout.depot_x, 0.0)} | {
        (layout.aisle_x(a), layout.position_y(p))
        for a in range(layout.n_aisles)
        for p in range(1, layout.positions_per_aisle + 1)
    }
    graph = _graph(layout)
    for source in walkable:
        expected = _dijkstra(graph, source)
        for target in walkable:
            assert shortest_distance(layout, source, target) == pytest.approx(expected[target])


@pytest.mark.parametrize(
    "layout",
    [
        WarehouseLayout(0, 4),
        WarehouseLayout(3, 0),
        WarehouseLayout(3, 4, location_length=0),
        WarehouseLayout(3, 4, aisle_spacing=-1),
        WarehouseLayout(3, 4, depot_x=11),
    ],
)
def test_invalid_layout(layout: WarehouseLayout) -> None:
    with pytest.raises(ValueError):
        layout.validate()
