"""Pruebas obligatorias de Telegram (contrato_hermes.md §7.6)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import TEST_KEY, user_headers

URL = "/api/integration/telegram"
ANTONIO, MARTA, RAFA, LUIS, VISITOR = (user_headers(i) for i in (1, 2, 3, 4, 7))
FORM = {
    "business_name": "  Bar Inventado  ",
    "tax_id": "b00000001",
    "address": "Calle Ficticia 1",
    "city": "Málaga",
    "contact_name": "Lucía Martín",
    "phone": "34600000055",
    "telegram_name": "Lucía",
}
ORDER = {
    "raw_text": "3 de agua",
    "lines": [{"product_code": "PRD-0001", "product_text": "agua", "quantity": 3}],
}


def tg(user: str) -> dict[str, str]:
    return {"X-API-Key": TEST_KEY, "X-Telegram-User-Id": user}


def me(client: TestClient, user: str) -> dict:
    res = client.get(f"{URL}/me", headers=tg(user))
    assert res.status_code == 200, res.text
    return res.json()


def register(client: TestClient, user: str, **changes):
    return client.post(f"{URL}/registrations", json={**FORM, **changes}, headers=tg(user))


def pending_id(client: TestClient, user: str) -> int:
    rows = client.get("/api/registrations?status=PENDIENTE", headers=ANTONIO).json()
    return next(r["id"] for r in rows if r["telegram_user_id"] == user)


def approve(client: TestClient, user: str, customer_id: int | None = None, headers=ANTONIO):
    return client.post(
        f"/api/registrations/{pending_id(client, user)}/approve",
        json={"customer_id": customer_id},
        headers=headers,
    )


def verify(client: TestClient, user: str, customer_id: int) -> None:
    assert register(client, user).status_code == 201
    assert approve(client, user, customer_id).status_code == 200


@pytest.mark.parametrize("user", [None, "abc", "12a", "1" * 21])
def test_identity_header_required(client: TestClient, seeded: Session, user: str | None) -> None:
    headers = {"X-API-Key": TEST_KEY} | ({"X-Telegram-User-Id": user} if user else {})
    assert client.get(f"{URL}/me", headers=headers).status_code == 422
    assert client.post(f"{URL}/orders", json=ORDER, headers=headers).status_code == 422
    assert client.post(f"{URL}/registrations", json=FORM, headers=headers).status_code == 422


def test_key_required(client: TestClient, seeded: Session) -> None:
    headers = {"X-Telegram-User-Id": "111"}
    assert client.get(f"{URL}/me", headers=headers).status_code == 401
    assert client.get(f"{URL}/orders", headers=headers).status_code == 401


def assert_blocked(client: TestClient, user: str) -> None:
    for res in (
        client.post(f"{URL}/orders", json=ORDER, headers=tg(user)),
        client.get(f"{URL}/orders", headers=tg(user)),
        client.get(f"{URL}/orders/PED-0009", headers=tg(user)),
    ):
        assert res.status_code == 403 and res.json()["code"] == "CLIENTE_NO_VERIFICADO"


def test_lifecycle_unknown_pending_rejected(client: TestClient, seeded: Session) -> None:
    body = me(client, "111")
    assert body["status"] == "SIN_ALTA" and body["customer"] is None and body["profile"] is None
    for field in ("Negocio:", "CIF:", "Dirección de entrega:", "Ciudad:", "Teléfono"):
        assert field in body["message_for_customer"]  # la plantilla para responder en un mensaje
    assert_blocked(client, "111")

    res = register(client, "111")
    assert res.status_code == 201 and res.json()["status"] == "PENDIENTE"
    assert "pendiente de aprobación" in res.json()["message_for_customer"]
    assert_blocked(client, "111")
    again = register(client, "111")
    assert again.status_code == 409 and again.json()["code"] == "ALTA_PENDIENTE"

    url = f"/api/registrations/{pending_id(client, '111')}/reject"
    assert client.post(url, json={"reason": "  "}, headers=RAFA).status_code == 422
    res = client.post(url, json={"reason": "El CIF no cuadra"}, headers=RAFA)
    assert res.status_code == 200 and res.json()["reviewed_by"] == "Rafa"
    body = me(client, "111")
    assert body["status"] == "RECHAZADA" and body["rejection_reason"] == "El CIF no cuadra"
    assert "El CIF no cuadra" in body["message_for_customer"]
    assert_blocked(client, "111")
    twice = client.post(url, json={"reason": "otra vez"}, headers=RAFA)
    assert twice.status_code == 409 and twice.json()["code"] == "ALTA_YA_REVISADA"
    assert register(client, "111").status_code == 201


def test_approve_as_new_customer_and_order(client: TestClient, seeded: Session) -> None:
    register(client, "111")
    res = approve(client, "111")
    assert res.status_code == 200, res.text
    assert res.json()["customer"] == "Bar Inventado" and res.json()["tax_id"] == "B00000001"
    url = f"/api/registrations/{res.json()['id']}/approve"
    twice = client.post(url, json={"customer_id": None}, headers=ANTONIO)
    assert twice.status_code == 409 and twice.json()["code"] == "ALTA_YA_REVISADA"

    body = me(client, "111")
    assert body["status"] == "VERIFICADO"
    assert body["customer"] == {"name": "Bar Inventado", "city": "Málaga"}
    assert body["profile"]["usual_products"] == [] and body["profile"]["last_order"] is None
    again = register(client, "111")
    assert again.status_code == 409 and again.json()["code"] == "YA_VERIFICADO"

    # No puede elegir otro cliente: los campos de teléfono o nombre se ignoran.
    sneaky = {**ORDER, "customer_phone": "34600000001", "customer_name": "Bar La Esquina"}
    res = client.post(f"{URL}/orders", json=sneaky, headers=tg("111"))
    assert res.status_code == 201 and res.json()["status"] == "CONFIRMADO", res.text
    order = max(client.get("/api/orders", headers=ANTONIO).json(), key=lambda o: o["id"])
    assert order["source"] == "TELEGRAM" and order["customer"] == "Bar Inventado"


def test_associate_existing_customer_gives_suggestions(client: TestClient, seeded: Session) -> None:
    register(client, "111", phone="34600000001")
    res = approve(client, "111")
    assert res.status_code == 409 and res.json()["code"] == "TELEFONO_EN_USO"
    assert me(client, "111")["status"] == "PENDIENTE"  # el 409 no la deja revisada
    assert approve(client, "111", 999).status_code == 422
    assert approve(client, "111", 1).status_code == 200

    body = me(client, "111")
    assert body["customer"]["name"] == "Bar La Esquina"
    first = body["profile"]["usual_products"][0]
    assert (first["code"], first["usual_quantity"], first["times_ordered"]) == ("PRD-0001", 3, 3)
    assert body["profile"]["order_every_days"] == 7.0
    assert body["profile"]["last_order"]["reference"] == "PED-0011"
    assert body["message_for_customer"].endswith("¿Te preparo lo de siempre?")


def test_each_account_sees_only_its_customer(client: TestClient, seeded: Session) -> None:
    verify(client, "111", 1)
    verify(client, "222", 2)
    a = client.post(f"{URL}/orders", json=ORDER, headers=tg("111")).json()["reference"]
    assert client.get(f"{URL}/orders/{a.lower()}", headers=tg("111")).status_code == 200
    for other in (a, "PED-0009", "PED-0001"):
        assert client.get(f"{URL}/orders/{other}", headers=tg("222")).status_code == 404
    refs = [o["reference"] for o in client.get(f"{URL}/orders?limit=10", headers=tg("222")).json()]
    assert refs == ["PED-0007"]
    assert len(client.get(f"{URL}/orders", headers=tg("111")).json()) == 3
    assert client.get(f"{URL}/orders?limit=11", headers=tg("111")).status_code == 422


def test_external_id_is_per_account(client: TestClient, seeded: Session) -> None:
    verify(client, "111", 1)
    verify(client, "222", 1)  # dos cuentas del mismo cliente
    body = {**ORDER, "external_id": "msg-1"}
    first = client.post(f"{URL}/orders", json=body, headers=tg("111"))
    repeat = client.post(f"{URL}/orders", json=body, headers=tg("111"))
    other = client.post(f"{URL}/orders", json=body, headers=tg("222"))
    assert [r.status_code for r in (first, repeat, other)] == [201, 200, 201]
    assert repeat.json()["reference"] == first.json()["reference"]
    assert other.json()["reference"] != first.json()["reference"]


@pytest.mark.parametrize(
    "changes",
    [
        {"business_name": " a "},
        {"tax_id": "12345678Z"},
        {"tax_id": "B0000001"},
        {"address": "x"},
        {"city": ""},
        {"phone": "+34 600"},
        {"telegram_name": "x" * 121},
    ],
)
def test_invalid_form(client: TestClient, seeded: Session, changes: dict) -> None:
    assert register(client, "111", **changes).status_code == 422


def test_who_can_see_and_review(client: TestClient, seeded: Session) -> None:
    rows = client.get("/api/registrations", headers=VISITOR).json()
    assert [r["business_name"] for r in rows] == ["Cafetería La Brisa"]
    assert client.get("/api/registrations", headers=LUIS).status_code == 403
    url = f"/api/registrations/{rows[0]['id']}"
    for headers in (VISITOR, LUIS, MARTA):
        res = client.post(f"{url}/approve", json={}, headers=headers)
        assert res.status_code == 403
        res = client.post(f"{url}/reject", json={"reason": "no"}, headers=headers)
        assert res.status_code == 403


def test_review_queues_a_notification_for_the_plugin(client: TestClient, seeded: Session) -> None:
    key = {"X-API-Key": TEST_KEY}
    assert client.get(f"{URL}/notifications").status_code == 401
    verify(client, "4040", 1)
    assert register(client, "5050", phone="34600000056").status_code == 201
    rejected = client.post(
        f"/api/registrations/{pending_id(client, '5050')}/reject",
        json={"reason": "el CIF no coincide"},
        headers=ANTONIO,
    )
    assert rejected.status_code == 200
    pending = client.get(f"{URL}/notifications", headers=key).json()
    assert [n["telegram_user_id"] for n in pending] == ["4040", "5050"]
    assert "aprobada" in pending[0]["text"] and "el CIF no coincide" in pending[1]["text"]
    for _ in range(2):  # idempotente
        assert (
            client.post(f"{URL}/notifications/{pending[0]['id']}/ack", headers=key).status_code
            == 204
        )
    assert [n["id"] for n in client.get(f"{URL}/notifications", headers=key).json()] == [
        pending[1]["id"]
    ]
    assert client.post(f"{URL}/notifications/999/ack", headers=key).status_code == 404
