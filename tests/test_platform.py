"""Pruebas del núcleo: arranque, rutas públicas, clave de integración, permisos y seed."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from dawnarc import models
from dawnarc.auth import ACTIONS, require
from dawnarc.config import settings
from dawnarc.db import Base, make_engine
from dawnarc.seed import AFTER_ROUTE, seed
from tests.conftest import SEED_NOW, TEST_KEY


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_app_mounts_every_module_router(client: TestClient) -> None:
    paths = set(client.get("/api/openapi.json").json()["paths"])
    assert {"/api/health", "/api/public/config", "/api/users", "/api/integration/catalog"} <= paths
    assert client.get("/panel/").status_code == 200
    assert client.get("/").status_code == 200


def test_public_config(client: TestClient) -> None:
    assert "whatsapp_number" in client.get("/api/public/config").json()


@pytest.mark.parametrize(
    "headers", [{}, {"X-API-Key": "mala"}, {"X-API-Key": "ñ-no-ascii".encode()}]
)
def test_integration_requires_key(client: TestClient, headers: dict[str, str | bytes]) -> None:
    res = client.get("/api/integration/catalog", headers=headers)
    assert res.status_code == 401
    assert res.json()["code"] == "NO_AUTORIZADO"


def test_integration_key_accepted(client: TestClient) -> None:
    # Con la clave correcta pasa la barrera (lo que haya detrás es de Pedidos).
    try:
        res = client.get("/api/integration/catalog", headers={"X-API-Key": TEST_KEY})
    except NotImplementedError:
        return
    assert res.status_code != 401


def test_users_listed(client: TestClient, seeded: Session) -> None:
    users = client.get("/api/users").json()
    assert [u["name"] for u in users][:3] == ["Antonio", "Marta", "Rafa"]
    assert {u["role"] for u in users} == {
        "GERENTE",
        "GESTOR_ALMACEN",
        "ENCARGADO",
        "MOZO",
        "VISITANTE",
    }


def test_require_rejects_unknown_action() -> None:
    with pytest.raises(KeyError):
        require("no.existe")
    assert all(roles for roles in ACTIONS.values())


def test_validation_and_404_errors_are_uniform(client: TestClient) -> None:
    res = client.get("/api/no-existe")
    assert res.status_code == 404 and set(res.json()) == {"detail", "code"}


def _dump(session: Session) -> str:
    data = {}
    for table in Base.metadata.sorted_tables:
        rows = session.execute(select(table).order_by(*table.primary_key.columns)).all()
        data[table.name] = [[str(v) for v in row] for row in rows]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def _seeded_dump(seed_value: int) -> str:
    eng = make_engine("sqlite://")
    Base.metadata.create_all(eng)
    with Session(eng) as s:
        seed(s, seed_value, now=SEED_NOW)
        return _dump(s)


def test_seed_is_reproducible() -> None:
    assert _seeded_dump(42) == _seeded_dump(42)
    assert _seeded_dump(42) != _seeded_dump(7)


def test_seed_contents(seeded: Session) -> None:
    s = seeded
    count = lambda m: s.scalar(select(func.count()).select_from(m))  # noqa: E731
    assert count(models.User) == 7
    assert count(models.Customer) == 8
    assert count(models.Location) == 6 * 20 * 2
    assert 35 <= count(models.Product) <= 45
    assert count(models.Order) == 8
    assert (
        s.scalar(select(models.Customer.phone).where(models.Customer.name == "Bar La Esquina"))
        == "34600000001"
    )

    aliases = [a for p in s.scalars(select(models.Product)) for a in p.aliases]
    assert not any("birra" in a for a in aliases)
    assert all(a == a.lower() for a in aliases)

    def stock(code: str) -> int:
        q = (
            select(func.sum(models.Inventory.stock))
            .join(models.Product)
            .where(models.Product.code == code)
        )
        return s.scalar(q) or 0

    assert stock("PRD-0001") >= 60 and stock("PRD-0014") >= 60
    assert s.scalar(
        select(models.Product.name).where(models.Product.code == "PRD-0001")
    ).startswith("Agua mineral 1,5 L")
    especial = s.scalar(select(models.Product).where(models.Product.name.like("Cerveza especial%")))
    assert especial is not None and "cerveza especial" in especial.aliases

    products = s.scalars(select(models.Product)).all()
    below = [p for p in products if stock(p.code) < p.min_stock]
    assert len(below) == 5  # 4 bajo mínimo + 1 sin stock
    assert sum(1 for p in products if stock(p.code) == 0) == 1

    faro = s.scalars(
        select(models.Order)
        .join(models.Customer)
        .where(models.Customer.name == "Restaurante El Faro")
    ).one()
    assert faro.status is models.OrderStatus.CONFIRMADO and len(faro.lines) == 12
    for order in s.scalars(select(models.Order)):
        assert order.events[0].from_status is None
        assert order.events[-1].to_status is order.status
        assert all(e.created_at <= SEED_NOW for e in order.events)
    # Los pedidos ya preparados llevan su ruta completada y sus salidas de stock (servicios reales).
    for order in s.scalars(select(models.Order).where(models.Order.status.in_(AFTER_ROUTE))):
        routes = s.scalars(
            select(models.PickingRoute).where(models.PickingRoute.order_id == order.id)
        )
        assert [r.status for r in routes] == [models.RouteStatus.COMPLETADA], order.reference
        exits = s.scalars(
            select(models.StockMovement).where(models.StockMovement.order_id == order.id)
        )
        assert {m.reason for m in exits} == {models.MovementReason.SALIDA_PEDIDO}, order.reference
    assert faro.created_at.tzinfo is not None
    assert faro.created_at.astimezone(UTC) < datetime(2026, 12, 9, 10, 0, tzinfo=UTC)


def test_visitor_account_is_read_only_and_cannot_pick_another_user(
    client: TestClient, seeded: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "visitor_account", "demo")
    visit = {"X-Panel-Account": "demo", "X-User-Id": "1"}  # pide ser Antonio: no cuela
    users = client.get("/api/users", headers=visit).json()
    assert [(u["name"], u["role"]) for u in users] == [("Visitante", "VISITANTE")]
    assert "orders.view" in users[0]["permissions"]
    assert "orders.review" not in users[0]["permissions"]
    assert client.get("/api/orders", headers=visit).status_code == 200
    assert client.get("/api/dashboard", headers=visit).status_code == 200
    assert client.get("/api/warehouse/routes/1", headers=visit).status_code == 200
    body = {"customer_id": 1, "lines": [{"product_id": 1, "quantity": 1}]}
    assert client.post("/api/orders", json=body, headers=visit).status_code == 403
    move = {"product_id": 1, "location_id": 1, "quantity": 5, "reason": "ENTRADA"}
    assert client.post("/api/warehouse/movements", json=move, headers=visit).status_code == 403
    # La cuenta del equipo sigue eligiendo usuario.
    team = {"X-Panel-Account": "equipo", "X-User-Id": "1"}
    assert client.post("/api/orders", json=body, headers=team).status_code == 201
    assert len(client.get("/api/users", headers=team).json()) == 7
