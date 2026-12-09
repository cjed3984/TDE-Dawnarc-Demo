from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from dawnarc.dashboard import router as dashboard
from dawnarc.models import Order, OrderStatus, PickingRoute, RouteStatus
from dawnarc.orders import service
from tests.conftest import SEED_NOW, user_headers

ANTONIO, LUIS = user_headers(1), user_headers(4)


def by_ref(session: Session, reference: str) -> Order:
    return session.query(Order).filter_by(reference=reference).one()


def status(client: TestClient, order_id: int, to: str, headers=ANTONIO):
    return client.post(f"/api/orders/{order_id}/status", json={"status": to}, headers=headers)


def new_order(client: TestClient, quantity: int = 2, product_id: int = 1) -> dict:
    body = {"customer_id": 1, "lines": [{"product_id": product_id, "quantity": quantity}]}
    res = client.post("/api/orders", json=body, headers=ANTONIO)
    assert res.status_code == 201, res.text
    return res.json()


def test_manual_order_flow(client: TestClient, seeded: Session) -> None:
    order = new_order(client)
    assert order["reference"] == "PED-0012" and order["status"] == "PENDIENTE_REVISION"
    res = status(client, order["id"], "CONFIRMADO")
    assert res.status_code == 200
    assert [e["actor"] for e in res.json()["events"]] == ["Antonio", "Antonio"]
    assert status(client, order["id"], "CANCELADO").json()["status"] == "CANCELADO"


def test_delivery_buttons(client: TestClient, seeded: Session) -> None:
    prepared = by_ref(seeded, "PED-0005").id
    assert status(client, prepared, "EN_REPARTO").status_code == 200
    assert status(client, prepared, "ENTREGADO").status_code == 200


@pytest.mark.parametrize(
    ("reference", "to"),
    [
        ("PED-0001", "CANCELADO"),  # entregado es terminal
        ("PED-0007", "EN_PREPARACION"),  # solo lo hace Almacén
        ("PED-0007", "ENTREGADO"),
        ("PED-0005", "CONFIRMADO"),
        ("PED-0003", "CANCELADO"),
    ],
)
def test_forbidden_transitions(
    client: TestClient, seeded: Session, reference: str, to: str
) -> None:
    res = status(client, by_ref(seeded, reference).id, to)
    assert res.status_code == 409 and res.json()["code"] == "TRANSICION_NO_PERMITIDA"


def test_review_edit_and_confirm(client: TestClient, seeded: Session) -> None:
    order = new_order(client, quantity=999)
    assert "solo hay 80" in order["review_reasons"][0]
    res = status(client, order["id"], "CONFIRMADO")
    assert res.status_code == 409 and res.json()["code"] == "PEDIDO_CON_PROBLEMAS"

    url = f"/api/orders/{order['id']}/lines"
    # Dos líneas del mismo producto cuentan juntas.
    split = {"lines": [{"product_id": 1, "quantity": 50}, {"product_id": 1, "quantity": 50}]}
    assert client.put(url, json=split, headers=ANTONIO).json()["review_reasons"]
    ok = {"lines": [{"product_id": 15, "quantity": 4}]}
    assert client.put(url, json=ok, headers=ANTONIO).json()["review_reasons"] == []
    assert status(client, order["id"], "CONFIRMADO").status_code == 200
    res = client.put(url, json=ok, headers=ANTONIO)
    assert res.status_code == 409 and res.json()["code"] == "PEDIDO_NO_EDITABLE"


def test_visitor_watches_but_cannot_change(client: TestClient, seeded: Session) -> None:
    visitor = user_headers(7)
    order_id = by_ref(seeded, "PED-0007").id
    for url in ("/api/orders", f"/api/orders/{order_id}", "/api/dashboard"):
        assert client.get(url, headers=visitor).status_code == 200
    lines = {"lines": [{"product_id": 1, "quantity": 1}]}
    assert status(client, order_id, "CANCELADO", visitor).status_code == 403
    res = client.put(f"/api/orders/{order_id}/lines", json=lines, headers=visitor)
    assert res.status_code == 403
    body = {"customer_id": 1, **lines}
    assert client.post("/api/orders", json=body, headers=visitor).status_code == 403


def test_visitor_does_not_see_personal_data(client: TestClient, seeded: Session) -> None:
    visitor = user_headers(7)
    order_id = by_ref(seeded, "PED-0007").id
    assert (
        client.get(f"/api/orders/{order_id}", headers=visitor).json()["customer_phone"] == "oculto"
    )
    assert client.get(f"/api/orders/{order_id}", headers=ANTONIO).json()["customer_phone"].isdigit()
    assert {c["phone"] for c in client.get("/api/customers", headers=visitor).json()} == {"oculto"}
    alta = client.get("/api/registrations", headers=visitor).json()[0]
    for field in (
        "telegram_user_id",
        "telegram_name",
        "tax_id",
        "address",
        "contact_name",
        "phone",
    ):
        assert alta[field] in ("oculto", None), field
    assert alta["business_name"] and alta["status"] == "PENDIENTE"
    assert client.get("/api/registrations", headers=ANTONIO).json()[0]["phone"].isdigit()


def test_mozo_cannot_see_or_change_orders(client: TestClient, seeded: Session) -> None:
    order_id = by_ref(seeded, "PED-0007").id
    assert client.get("/api/orders", headers=LUIS).status_code == 403  # trabaja desde «Mis rutas»
    assert status(client, order_id, "CANCELADO", LUIS).status_code == 403
    body = {"customer_id": 1, "lines": [{"product_id": 1, "quantity": 1}]}
    assert client.post("/api/orders", json=body, headers=LUIS).status_code == 403
    lines = {"lines": body["lines"]}
    assert client.put(f"/api/orders/{order_id}/lines", json=lines, headers=LUIS).status_code == 403


@pytest.mark.parametrize(
    "body",
    [
        {"customer_id": 1, "lines": []},
        {"customer_id": 1, "lines": [{"product_id": 1, "quantity": 1000}]},
        {"customer_id": 1, "lines": [{"product_id": 999, "quantity": 1}]},
        {"customer_id": 999, "lines": [{"product_id": 1, "quantity": 1}]},
    ],
)
def test_invalid_manual_order(client: TestClient, seeded: Session, body: dict) -> None:
    assert client.post("/api/orders", json=body, headers=ANTONIO).status_code == 422


def test_list_filters_and_since(client: TestClient, seeded: Session) -> None:
    all_orders = client.get("/api/orders", headers=ANTONIO).json()
    assert len(all_orders) == 11
    confirmed = client.get("/api/orders?status=CONFIRMADO", headers=ANTONIO).json()
    assert {o["status"] for o in confirmed} == {"CONFIRMADO"}
    order = by_ref(seeded, "PED-0002")
    order.updated_at = datetime(2031, 1, 1, tzinfo=UTC)
    seeded.commit()
    since = {"since": "2030-01-01T00:00:00Z"}
    changed = client.get("/api/orders", params=since, headers=ANTONIO).json()
    assert [o["id"] for o in changed] == [order.id]
    assert client.get("/api/customers", headers=ANTONIO).json()[0]["name"]
    assert len(client.get("/api/warehouse/products", headers=ANTONIO).json()) == 40
    assert client.get("/api/orders/999", headers=ANTONIO).status_code == 404


def test_detail_shows_active_route(client: TestClient, seeded: Session) -> None:
    order = by_ref(seeded, "PED-0007")
    for state in (RouteStatus.GENERADA, RouteStatus.ANULADA):
        seeded.add(
            PickingRoute(
                order_id=order.id,
                layout_id=1,
                heuristic="combined",
                status=state,
                distance=60.0,
                baseline_distance=100.5,
                improvement_pct=40.3,
            )
        )
    seeded.commit()
    detail = client.get(f"/api/orders/{order.id}", headers=ANTONIO).json()
    assert detail["route"]["status"] == "GENERADA"
    assert len(detail["lines"]) == 12 and detail["lines"][0]["available"] > 0


def test_warehouse_contract(seeded: Session) -> None:
    order = by_ref(seeded, "PED-0007")
    for mark in (service.mark_prepared, service.mark_route_cancelled):
        with pytest.raises(service.DomainError):
            mark(seeded, order.id, 4)  # todavía no está en preparación

    order.status = OrderStatus.EN_PREPARACION
    service.mark_route_cancelled(seeded, order.id, 3)
    assert order.status is OrderStatus.CONFIRMADO and order.events[-1].actor == "Rafa"
    order.status = OrderStatus.EN_PREPARACION
    service.mark_prepared(seeded, order.id, 4)
    assert order.status is OrderStatus.PREPARADO and order.events[-1].actor == "Luis"


def test_dashboard(client: TestClient, seeded: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dashboard, "utcnow", lambda: SEED_NOW)
    seeded_saved = client.get("/api/dashboard", headers=ANTONIO).json()["saved_meters"]
    assert seeded_saved > 0  # rutas completadas del seed
    seeded.add(
        PickingRoute(
            order_id=1,
            layout_id=1,
            heuristic="combined",
            status=RouteStatus.COMPLETADA,
            distance=60.0,
            baseline_distance=100.5,
            improvement_pct=40.3,
        )
    )
    seeded.commit()
    order = seeded.get(Order, new_order(client)["id"])  # en revisión, pero de otro día:
    assert order is not None
    order.created_at = SEED_NOW - timedelta(days=3)  # con la fecha real fallaba el día de SEED_NOW
    seeded.commit()
    data = client.get("/api/dashboard", headers=ANTONIO).json()
    assert data["orders_today"] == 5 and data["auto_confirmed_pct"] == 60
    assert data["orders_today_by_status"]["CONFIRMADO"] == 2
    assert data["in_review"] == 1 and data["saved_meters"] == pytest.approx(seeded_saved + 40.5)
    assert data["below_min_count"] >= 5 and len(data["below_min"]) == 5
