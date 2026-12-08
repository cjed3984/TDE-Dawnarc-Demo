"""Pruebas obligatorias del contrato con Hermes (§6) y de la confirmación automática."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from dawnarc.config import settings
from tests.conftest import TEST_KEY, user_headers

KEY = {"X-API-Key": TEST_KEY}
URL = "/api/integration"
PHONE = "34600000001"
AGUA = {"product_code": "PRD-0001", "product_text": "cajas de agua", "quantity": 3,
        "confidence": 0.95}  # fmt: skip


def payload(external_id: str = "wamid.1", **changes) -> dict:
    return {
        "external_id": external_id,
        "customer_phone": PHONE,
        "customer_name": "Bar La Esquina",
        "raw_text": "Mándame 3 de agua y 2 de cerveza rubia",
        "lines": [AGUA, {"product_text": "cerveza rubia", "quantity": 2}],
        **changes,
    }


def post(client: TestClient, body: dict):
    return client.post(f"{URL}/orders", json=body, headers=KEY)


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "otra"}])
def test_key_required(client: TestClient, seeded: Session, headers: dict) -> None:
    assert client.get(f"{URL}/catalog", headers=headers).status_code == 401
    assert client.post(f"{URL}/orders", json=payload(), headers=headers).status_code == 401
    assert client.get(f"{URL}/orders?phone={PHONE}", headers=headers).status_code == 401


def test_catalog(client: TestClient, seeded: Session) -> None:
    items = {p["code"]: p for p in client.get(f"{URL}/catalog", headers=KEY).json()}
    assert items["PRD-0001"]["available"] is True
    assert items["PRD-0023"]["available"] is False
    assert set(items["PRD-0001"]) == {"code", "name", "unit", "aliases", "available"}


def test_clear_order_is_confirmed_and_idempotent(client: TestClient, seeded: Session) -> None:
    res = post(client, payload())
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["status"] == "CONFIRMADO" and body["review_reasons"] == []
    assert body["reference"] == "PED-0012"
    assert [ln["product_code"] for ln in body["lines"]] == ["PRD-0001", "PRD-0014"]
    assert all(ln["matched"] and ln["available"] for ln in body["lines"])
    assert "PED-0012 está confirmado: 3 × Agua" in body["message_for_customer"]

    again = post(client, payload())
    assert again.status_code == 200 and again.json()["reference"] == "PED-0012"
    orders = client.get("/api/orders", headers=user_headers(1)).json()
    assert len(orders) == 12
    detail = client.get(
        f"/api/orders/{max(o['id'] for o in orders)}", headers=user_headers(1)
    ).json()
    assert [(e["actor"], e["note"]) for e in detail["events"]] == [
        ("hermes", "Recibido por Hermes"),
        ("sistema", "Confirmado automáticamente"),
    ]


def test_repeated_external_id_from_other_phone(client: TestClient, seeded: Session) -> None:
    post(client, payload())
    res = post(client, payload(customer_phone="34600000002"))
    assert res.status_code == 422 and "PED-" not in res.text


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"lines": [{"product_text": "birra de la buena", "quantity": 4}]},
         'No reconozco "birra de la buena"'),
        ({"lines": [{"product_code": "PRD-9999", "product_text": "agua", "quantity": 1}]},
         'No reconozco "agua"'),
        ({"lines": [{**AGUA, "quantity": 999}]}, "solo hay 80"),
        ({"lines": [{**AGUA, "confidence": 0.5}]}, "No tengo claro"),
        ({"customer_phone": "34600009999"}, "Cliente nuevo"),
        ({"needs_review": True}, "pide que lo revise"),
    ],
)  # fmt: skip
def test_each_review_reason(
    client: TestClient, seeded: Session, changes: dict, reason: str
) -> None:
    body = post(client, payload(**changes)).json()
    assert body["status"] == "PENDIENTE_REVISION" and body["needs_review"] is True
    assert len(body["review_reasons"]) == 1 and reason in body["review_reasons"][0]
    assert "lo revisa ahora una persona" in body["message_for_customer"]


def test_new_customer_stays_new_until_confirmed(client: TestClient, seeded: Session) -> None:
    new = {"customer_phone": "34600009999"}
    post(client, payload("a", **new))
    assert post(client, payload("b", **new)).json()["status"] == "PENDIENTE_REVISION"
    orders = client.get("/api/orders", headers=user_headers(1)).json()
    order_id = max(o["id"] for o in orders)
    client.post(
        f"/api/orders/{order_id}/status", json={"status": "CONFIRMADO"}, headers=user_headers(1)
    )
    assert post(client, payload("c", **new)).json()["status"] == "CONFIRMADO"


def test_auto_confirm_disabled(
    client: TestClient, seeded: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "auto_confirm", False)
    assert post(client, payload()).json()["status"] == "PENDIENTE_REVISION"


@pytest.mark.parametrize(
    "changes",
    [
        {"raw_text": "a" * 2001},
        {"lines": [{**AGUA, "quantity": 0}]},
        {"lines": [{**AGUA, "quantity": 1000}]},
        {"lines": []},
        {"lines": [AGUA] * 51},
        {"customer_phone": "+34 600"},
        {"external_id": "x" * 129},
    ],
)
def test_invalid_payload(client: TestClient, seeded: Session, changes: dict) -> None:
    assert post(client, payload(**changes)).status_code == 422


def test_status_queries(client: TestClient, seeded: Session) -> None:
    reference = post(client, payload()).json()["reference"]
    res = client.get(f"{URL}/orders/{reference}?phone={PHONE}", headers=KEY).json()
    assert res["status_label"] == "Confirmado" and res["updated_at"].endswith("Z")
    assert res["message_for_customer"] == f"Tu pedido {reference} está confirmado."
    other = client.get(f"{URL}/orders/{reference}?phone=34600000002", headers=KEY)
    assert other.status_code == 404
    assert client.get(f"{URL}/orders/{reference}", headers=KEY).status_code == 422

    post(client, payload("wamid.2"))
    last = client.get(f"{URL}/orders?phone={PHONE}&limit=1", headers=KEY).json()
    assert [o["reference"] for o in last] == ["PED-0013"]
    assert client.get(f"{URL}/orders?phone=34600005555", headers=KEY).json() == []
    assert client.get(f"{URL}/orders?phone={PHONE}&limit=11", headers=KEY).status_code == 422


def test_stock_promised_to_confirmed_orders_is_not_offered_twice(
    client: TestClient, seeded: Session
) -> None:
    # 80 packs de agua en el seed: el primer pedido de 50 se confirma solo, el segundo no.
    big = {**AGUA, "quantity": 50}
    first = post(client, payload("wamid.big1", lines=[big])).json()
    assert first["status"] == "CONFIRMADO"
    second = post(client, payload("wamid.big2", lines=[big])).json()
    assert second["status"] == "PENDIENTE_REVISION"
    assert second["review_reasons"] == [
        "De Agua mineral 1,5 L (pack de 6) solo hay 30 (pack) y pide 50"
    ]
