"""Sugerencias a partir del historial de un cliente (contrato_hermes.md §7.1). Función pura."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from itertools import pairwise
from statistics import median
from typing import Any

# (fecha del pedido, [(código, nombre, cantidad)]); solo pedidos no cancelados.
PastOrder = tuple[datetime, Sequence[tuple[str, str, int]]]


def build_profile(orders: Iterable[PastOrder], today: date) -> dict[str, Any]:
    history = sorted(orders, key=lambda o: o[0])
    names: dict[str, str] = {}
    quantities: dict[str, list[int]] = {}  # por producto, una por pedido, de antiguo a reciente
    for _, lines in history:
        in_order: Counter[str] = Counter()
        for code, name, quantity in lines:
            names[code] = name
            in_order[code] += quantity
        for code, quantity in in_order.items():
            quantities.setdefault(code, []).append(quantity)

    def usual(values: list[int]) -> int:
        # La que más repite; Counter conserva el orden de inserción, así que al recorrer de
        # reciente a antiguo el empate lo gana la del pedido más reciente.
        return Counter(reversed(values)).most_common(1)[0][0]

    ranked = sorted(quantities, key=lambda c: (-len(quantities[c]), -sum(quantities[c]), c))
    every = expected = None
    if len(history) >= 3:
        gaps = [(b[0] - a[0]).total_seconds() / 86400 for a, b in pairwise(history)]
        every = round(median(gaps), 1)
        expected = (history[-1][0] + timedelta(days=every)).date()
    return {
        "usual_products": [
            {
                "code": code,
                "name": names[code],
                "usual_quantity": usual(quantities[code]),
                "times_ordered": len(quantities[code]),
            }
            for code in ranked[:5]
        ],
        "order_every_days": every,
        "next_order_expected": expected,
        "order_due": expected is not None and today >= expected,
    }
