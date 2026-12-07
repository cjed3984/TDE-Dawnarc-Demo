from __future__ import annotations

from dawnarc.warehouse.allocation import Allocation, LineRequest, Shortage, StockEntry, allocate
from dawnarc.warehouse.geometry import WarehouseLayout

LAYOUT = WarehouseLayout(3, 10)
LOCATIONS = {1: (0, 1), 2: (0, 8), 3: (2, 1)}  # de más cerca a más lejos del depósito: 1, 2, 3


def run(lines: list[LineRequest], stock: dict[int, int]) -> tuple[list[Allocation], list[Shortage]]:
    entries = [StockEntry(loc, 7, units) for loc, units in stock.items()]
    return allocate(lines, entries, LAYOUT, LOCATIONS)


def test_nearest_location_with_enough_stock() -> None:
    assert run([LineRequest(1, 7, 5)], {1: 2, 2: 9, 3: 9}) == ([Allocation(1, 2, 5)], [])


def test_split_greedily_by_nearness() -> None:
    got, short = run([LineRequest(1, 7, 8)], {3: 4, 2: 3, 1: 2})
    assert got == [Allocation(1, 1, 2), Allocation(1, 2, 3), Allocation(1, 3, 3)]
    assert short == []


def test_shortage_has_no_partial_picking() -> None:
    assert run([LineRequest(1, 7, 10)], {1: 4}) == ([], [Shortage(1, 7, 10, 4)])
    assert allocate([LineRequest(1, 99, 1)], [], LAYOUT, LOCATIONS)[1] == [Shortage(1, 99, 1, 0)]


def test_two_lines_of_the_same_product() -> None:
    got, short = run([LineRequest(1, 7, 4), LineRequest(2, 7, 4)], {1: 5, 2: 0})
    assert got == [Allocation(1, 1, 4)]
    assert short == [Shortage(2, 7, 4, 1)]
