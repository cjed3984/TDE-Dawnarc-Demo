from __future__ import annotations

import pytest
from sqlalchemy import func, select

from dawnarc.models import Inventory
from dawnarc.warehouse import service as warehouse


@pytest.fixture(autouse=True)
def stock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sustituye al stub de Almacén: suma el inventario del seed."""

    def _available(session, lines):
        return {
            pid: session.scalar(
                select(func.coalesce(func.sum(Inventory.stock), 0)).where(
                    Inventory.product_id == pid
                )
            )
            for pid, _ in lines
        }

    monkeypatch.setattr(warehouse, "check_availability", _available)
