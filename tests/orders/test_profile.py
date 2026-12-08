from __future__ import annotations

from datetime import UTC, date, datetime

from dawnarc.orders.profile import build_profile


def order(day: int, *lines: tuple[str, int]):
    return datetime(2026, 11, day, 12, tzinfo=UTC), [(c, f"Producto {c}", q) for c, q in lines]


def test_fewer_than_three_orders_has_no_cadence() -> None:
    profile = build_profile([order(1, ("A", 2)), order(8, ("A", 2))], date(2026, 12, 1))
    assert profile["order_every_days"] is None and profile["next_order_expected"] is None
    assert profile["order_due"] is False
    empty = build_profile([], date(2026, 12, 1))
    assert empty["usual_products"] == [] and empty["order_due"] is False


def test_median_usual_quantity_and_ranking() -> None:
    history = [  # desordenado a propósito
        order(18, ("A", 5), ("B", 9)),
        order(1, ("A", 3), ("C", 1)),
        order(8, ("A", 3), ("B", 1)),
        order(11, ("A", 2), ("A", 3)),  # dos líneas del mismo producto: 5 en ese pedido
    ]
    profile = build_profile(history, date(2026, 11, 24))
    products = profile["usual_products"]
    assert [(p["code"], p["times_ordered"]) for p in products] == [("A", 4), ("B", 2), ("C", 1)]
    assert products[0]["usual_quantity"] == 5  # 3 y 5 empatan: gana la más reciente
    assert products[1]["usual_quantity"] == 9
    assert profile["order_every_days"] == 7.0  # huecos 7, 3, 7
    assert profile["next_order_expected"] == date(2026, 11, 25)
    assert profile["order_due"] is False
    assert build_profile(history, date(2026, 11, 25))["order_due"] is True


def test_at_most_five_products() -> None:
    lines = [(code, 1) for code in "ABCDEFG"]
    assert len(build_profile([order(1, *lines)], date(2026, 11, 2))["usual_products"]) == 5
