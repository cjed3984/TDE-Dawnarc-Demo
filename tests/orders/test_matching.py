from __future__ import annotations

import pytest

from dawnarc.orders.matching import match_product
from dawnarc.seed import PRODUCTS

CATALOG = [(i, [name, *aliases]) for i, (name, _, aliases, _) in enumerate(PRODUCTS, start=1)]


@pytest.mark.parametrize(
    "text", ["agua grande", "packs de agua grande", "AGUA Grande", "botellas de agua"]
)
def test_exact_alias(text: str) -> None:
    assert match_product(text, CATALOG) == (1, 1.0)


def test_accents_and_case() -> None:
    assert match_product("Sangria", CATALOG) == (23, 1.0)
    assert match_product("TÓNICA", CATALOG) == (8, 1.0)


def test_approximate_name() -> None:
    match = match_product("cervesa rubia", CATALOG)
    assert match is not None and match[0] == 14 and 0.75 <= match[1] < 1.0


@pytest.mark.parametrize("text", ["birra de la buena", "cajas de", "???"])
def test_unknown(text: str) -> None:
    assert match_product(text, CATALOG) is None
