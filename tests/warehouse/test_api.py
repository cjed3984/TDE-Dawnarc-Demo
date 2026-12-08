"""Servicio y API de almacén, con el servicio de pedidos real."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from dawnarc.models import (
    Inventory,
    Order,
    OrderLine,
    OrderSource,
    OrderStatus,
    Product,
    StockMovement,
)
from dawnarc.warehouse import service
from tests.conftest import user_headers

GERENTE, GESTOR, ENCARGADO, LUIS, ANA = map(user_headers, (1, 2, 3, 4, 5))
W = "/api/warehouse"


def new_order(session: Session, *lines: tuple[str, int], ref: str = "PED-9001") -> Order:
    products = {p.code: p for p in session.scalars(select(Product))}
    order = Order(
        reference=ref,
        source=OrderSource.MANUAL,
        status=OrderStatus.CONFIRMADO,
        lines=[
            OrderLine(product_id=products[code].id, product_text=code, quantity=quantity)
            for code, quantity in lines
        ],
    )
    session.add(order)
    session.commit()
    return order


def stock_of(session: Session, code: str) -> int:
    session.expire_all()
    query = select(func.sum(Inventory.stock)).join(Product).where(Product.code == code)
    return session.scalar(query) or 0


def movements_of(session: Session, order: Order) -> int:
    query = select(func.count(StockMovement.id)).where(StockMovement.order_id == order.id)
    return session.scalar(query) or 0


def last_event(session: Session, order: Order) -> tuple[OrderStatus, str]:
    session.expire_all()
    event = order.events[-1]
    return event.to_status, event.actor


def generate(client: TestClient, order: Order, **body: Any) -> dict[str, Any]:
    body.setdefault("assigned_user_id", 4)
    res = client.post(f"{W}/orders/{order.id}/routes", json=body, headers=ENCARGADO)
    assert res.status_code == 201, res.text
    return res.json()


def confirm(client: TestClient, route: dict[str, Any], seq: int, code: str, who=LUIS) -> Any:
    url = f"{W}/routes/{route['id']}/stops/{seq}/confirm"
    return client.post(url, json={"scanned_code": code}, headers=who)


def test_full_picking_flow(client: TestClient, seeded: Session) -> None:
    order = new_order(seeded, ("PRD-0001", 3), ("PRD-0014", 2), ("PRD-0023", 1))
    before = stock_of(seeded, "PRD-0001"), stock_of(seeded, "PRD-0014")
    route = generate(client, order)
    assert route["status"] == "GENERADA" and route["heuristic"] == "combined"
    assert route["order_reference"] == "PED-9001"
    assert [s["product_name"] for s in route["shortages"]] and len(route["shortages"]) == 1
    assert [s["seq"] for s in route["stops"]] == list(range(1, len(route["stops"]) + 1))
    seeded.refresh(order)
    assert order.status == OrderStatus.EN_PREPARACION
    assert order.events[-1].actor == "Rafa"

    first, last = route["stops"][0], route["stops"][-1]
    assert confirm(client, route, 1, "P99-999-L").json()["code"] == "ESCANEO_INCORRECTO"
    res = confirm(client, route, 2, route["stops"][1]["location_code"])
    assert res.status_code == 409 and res.json()["code"] == "PARADA_FUERA_DE_ORDEN"

    # vale el código de la ubicación o el de su producto, sin distinguir mayúsculas
    res = confirm(client, route, 1, f" {first['location_code'].lower()} ")
    assert res.json()["status"] == "EN_CURSO" and res.json()["n_picked"] == 1
    assert (stock_of(seeded, "PRD-0001"), stock_of(seeded, "PRD-0014")) == before
    for stop in route["stops"][1:]:
        res = confirm(client, route, stop["seq"], stop["items"][0]["product_code"])
    assert res.json()["status"] == "COMPLETADA", res.text

    assert stock_of(seeded, "PRD-0001") == before[0] - 3
    assert stock_of(seeded, "PRD-0014") == before[1] - 2
    moves = client.get(f"{W}/movements?order_id={order.id}", headers=ENCARGADO).json()
    assert sorted(m["quantity"] for m in moves) == [-3, -2]
    assert {m["reason"] for m in moves} == {"SALIDA_PEDIDO"}
    assert last_event(seeded, order) == (OrderStatus.PREPARADO, "Luis")
    assert order.status == OrderStatus.PREPARADO
    assert confirm(client, route, last["seq"], last["location_code"]).status_code == 409


def test_completion_is_atomic(client: TestClient, seeded: Session) -> None:
    order = new_order(seeded, ("PRD-0001", 3))
    route = generate(client, order)
    before = stock_of(seeded, "PRD-0001")
    seeded.refresh(order)
    order.status = OrderStatus.CONFIRMADO  # así el mark_prepared real rechaza la transición
    seeded.commit()
    assert confirm(client, route, 1, route["stops"][0]["location_code"]).status_code == 409
    assert stock_of(seeded, "PRD-0001") == before
    assert movements_of(seeded, order) == 0
    again = client.get(f"{W}/routes/{route['id']}", headers=LUIS).json()
    assert again["status"] == "GENERADA" and again["n_picked"] == 0


def test_completion_without_stock_changes_nothing(client: TestClient, seeded: Session) -> None:
    order = new_order(seeded, ("PRD-0001", 3))
    route = generate(client, order)
    stop = route["stops"][0]
    product = stop["items"][0]["product_id"]
    row = seeded.scalar(
        select(Inventory).where(
            Inventory.product_id == product, Inventory.location_id == stop["location_id"]
        )
    )
    assert row is not None
    row.stock = 1
    seeded.commit()
    res = confirm(client, route, 1, stop["location_code"])
    assert res.status_code == 409 and res.json()["code"] == "STOCK_INSUFICIENTE"
    assert movements_of(seeded, order) == 0


def test_permissions(client: TestClient, seeded: Session) -> None:
    order = new_order(seeded, ("PRD-0001", 1))
    assert client.post(f"{W}/orders/{order.id}/routes", headers=LUIS).status_code == 403
    assert client.post(f"{W}/orders/{order.id}/compare", headers=LUIS).status_code == 403
    route = generate(client, order)
    url = f"{W}/routes/{route['id']}"
    assert client.get(url, headers=LUIS).status_code == 200
    assert client.get(url, headers=ANA).status_code == 403
    assert client.get(f"{W}/routes", headers=ANA).json() == []
    mine = client.get(f"{W}/routes?order_id={order.id}", headers=LUIS).json()
    assert [r["id"] for r in mine] == [route["id"]]
    code = route["stops"][0]["location_code"]
    assert confirm(client, route, 1, code, who=ANA).status_code == 403
    assert confirm(client, route, 1, code, who=GERENTE).status_code == 403
    assert client.get(url).status_code == 401
    assert client.delete(url, headers=GERENTE).status_code == 405
    assert confirm(client, route, 1, code, who=ENCARGADO).status_code == 200


def test_stock_views_by_role(client: TestClient, seeded: Session) -> None:
    visitor = user_headers(7)
    for path in ("products", "movements", "locations"):
        assert client.get(f"{W}/{path}", headers=LUIS).status_code == 403, path
        assert client.get(f"{W}/{path}", headers=visitor).status_code == 200, path
    assert client.get(f"{W}/layout", headers=visitor).status_code == 200


def test_create_route_errors(client: TestClient, seeded: Session) -> None:
    order = new_order(seeded, ("PRD-0001", 1))
    url = f"{W}/orders/{order.id}/routes"

    def code(body: dict[str, Any]) -> str:
        return client.post(url, json=body, headers=GERENTE).json()["code"]

    assert code({"heuristic": "magic"}) == "HEURISTICA_DESCONOCIDA"
    assert code({"assigned_user_id": 1}) == "OPERARIO_NO_VALIDO"
    assert code({"extra": 1}) == "DATOS_INVALIDOS"
    assert client.post(f"{W}/orders/999/routes", headers=GERENTE).status_code == 404
    empty = new_order(seeded, ("PRD-0023", 1), ref="PED-9002")
    res = client.post(f"{W}/orders/{empty.id}/routes", headers=GERENTE)
    assert res.json()["code"] == "SIN_STOCK"
    seeded.refresh(empty)
    assert empty.status == OrderStatus.CONFIRMADO  # no se queda a medias
    generate(client, order)
    assert code({}) == "PEDIDO_NO_CONFIRMADO"


def test_recalculate_and_cancel(client: TestClient, seeded: Session) -> None:
    order = new_order(seeded, ("PRD-0001", 3), ("PRD-0014", 2))
    started = generate(client, order)
    confirm(client, started, 1, started["stops"][0]["location_code"])
    res = client.post(f"{W}/routes/{started['id']}/recalculate", json={}, headers=GESTOR)
    assert res.json()["code"] == "RUTA_EN_CURSO"  # con paradas recogidas no se recalcula
    client.patch(f"{W}/routes/{started['id']}/status", json={"status": "ANULADA"}, headers=GESTOR)

    old = generate(client, order)
    res = client.post(
        f"{W}/routes/{old['id']}/recalculate", json={"heuristic": "return"}, headers=GESTOR
    )
    new = res.json()
    assert new["replaces_route_id"] == old["id"] and new["heuristic"] == "return"
    assert new["assigned_user_id"] == 4
    assert client.get(f"{W}/routes/{old['id']}", headers=GESTOR).json()["status"] == "RECALCULADA"
    assert last_event(seeded, order) == (OrderStatus.EN_PREPARACION, "Rafa")

    body = {"status": "ANULADA"}
    res = client.patch(f"{W}/routes/{old['id']}/status", json=body, headers=GESTOR)
    assert res.json()["code"] == "TRANSICION_NO_PERMITIDA"
    bad = client.patch(
        f"{W}/routes/{new['id']}/status", json={"status": "COMPLETADA"}, headers=GESTOR
    )
    assert bad.status_code == 422
    res = client.patch(f"{W}/routes/{new['id']}/status", json=body, headers=GESTOR)
    assert res.json()["status"] == "ANULADA"
    assert last_event(seeded, order) == (OrderStatus.CONFIRMADO, "Marta")
    generate(client, order)  # se puede generar otra


def test_active_routes_reserve_stock(client: TestClient, seeded: Session) -> None:
    product = seeded.scalar(select(Product).where(Product.code == "PRD-0001"))
    assert product is not None
    total = stock_of(seeded, "PRD-0001")
    lines = [(product.id, 1)]
    assert service.check_availability(seeded, [*lines, (999, 1)]) == {product.id: total, 999: 0}
    order = new_order(seeded, ("PRD-0001", 5))
    generate(client, order)
    seeded.expire_all()
    assert service.check_availability(seeded, lines) == {product.id: total - 5}
    # el propio pedido no se resta a sí mismo
    pick = client.get(f"{W}/orders/{order.id}/pick-list", headers=LUIS).json()
    assert not pick["lines"][0]["shortage"]
    assert sum(p["quantity"] for p in pick["lines"][0]["locations"]) == 5


def test_compare(client: TestClient, seeded: Session) -> None:
    big = seeded.scalar(select(Order).where(Order.reference == "PED-0007"))
    assert big is not None
    body = client.post(f"{W}/orders/{big.id}/compare", headers=GERENTE).json()
    distances = [r["distance"] for r in body["results"]]
    assert len(distances) == 6 and distances == sorted(distances)
    assert body["baseline_distance"] > 0
    saved = client.get(f"{W}/routes?order_id={big.id}", headers=GERENTE).json()
    assert saved == []  # no guarda nada


def test_manual_movements(client: TestClient, seeded: Session) -> None:
    (product,) = client.get(f"{W}/products?q=PRD-0008", headers=ENCARGADO).json()
    assert product["below_min"] and product["stock"] == 3
    place = product["locations"][0]
    body = {"product_id": product["id"], "location_id": place["location_id"]}

    def post(quantity: int, reason: str, who=GESTOR) -> Any:
        return client.post(
            f"{W}/movements", json={**body, "quantity": quantity, "reason": reason}, headers=who
        )

    assert post(10, "ENTRADA", LUIS).status_code == 403
    assert post(10, "ENTRADA", ENCARGADO).status_code == 403
    assert post(0, "AJUSTE").status_code == 422
    assert post(-1, "ENTRADA").status_code == 422
    assert post(1, "SALIDA_PEDIDO").status_code == 422
    assert post(1000, "ENTRADA").status_code == 422
    res = post(-4, "AJUSTE")
    assert res.status_code == 409 and res.json()["code"] == "STOCK_INSUFICIENTE"
    res = post(10, "ENTRADA")
    assert res.status_code == 201 and res.json()["user_name"] == "Marta"
    assert post(-13, "AJUSTE").status_code == 201
    assert stock_of(seeded, "PRD-0008") == 0
    assert (
        len(client.get(f"{W}/movements?product_id={product['id']}", headers=ENCARGADO).json()) == 2
    )

    # una entrada en una ubicación nueva crea la fila de inventario
    empty = next(
        x for x in client.get(f"{W}/locations", headers=ENCARGADO).json() if not x["products"]
    )
    body["location_id"] = empty["id"]
    assert post(2, "ENTRADA").status_code == 201
    assert stock_of(seeded, "PRD-0008") == 2
    body["location_id"] = 9999
    assert post(2, "ENTRADA").status_code == 404


def test_catalog_endpoints(client: TestClient, seeded: Session) -> None:
    assert len(client.get("/api/heuristics", headers=LUIS).json()) == 6
    layout = client.get(f"{W}/layout", headers=LUIS).json()
    assert layout["aisle_x"] == [0, 5, 10, 15, 20, 25] and layout["aisle_length"] == 24
    low = client.get(f"{W}/products?below_min=true", headers=ENCARGADO).json()
    assert {"PRD-0023", "PRD-0008"} <= {p["code"] for p in low}
    assert client.get(f"{W}/products?q=limon", headers=ENCARGADO).json()  # sin tildes


def test_preview_saves_nothing(client: TestClient, seeded: Session) -> None:
    visitor = user_headers(7)
    order = new_order(seeded, ("PRD-0001", 2), ("PRD-0008", 1), ("PRD-0020", 3))
    url = f"{W}/orders/{order.id}/preview"
    before = len(client.get(f"{W}/routes", headers=ENCARGADO).json())
    for who in (visitor, LUIS):
        data = client.post(url, json={"heuristic": "best"}, headers=who).json()
        assert data["winner"] != "best" and data["winner_name"]
        ranking = data["comparison"]
        assert len(ranking) == 5 and ranking[0]["distance"] == data["distance"]
    layout = client.get(f"{W}/layout", headers=visitor).json()
    for stop in data["stops"]:  # el índice de cada parada cae en su sitio del trazado
        point = data["waypoints"][stop["waypoint_index"]]
        assert point["x"] == layout["aisle_x"][stop["aisle"]]
        assert point["y"] == pytest.approx(
            (stop["position"] - 0.5) * layout["location_length"], abs=1e-3
        )
    indices = [s["waypoint_index"] for s in data["stops"]]
    assert indices == sorted(indices) and len(indices) == 3
    points = [(p["x"], p["y"]) for p in data["waypoints"]]
    length = sum(
        abs(a - c) + abs(b - d) for (a, b), (c, d) in zip(points, points[1:], strict=False)
    )
    assert length == pytest.approx(data["distance"], abs=0.01)  # partir no cambia el recorrido

    assert len(client.get(f"{W}/routes", headers=ENCARGADO).json()) == before
    seeded.refresh(order)
    assert order.status == OrderStatus.CONFIRMADO
    assert client.post(url, json={"heuristic": "nope"}, headers=visitor).status_code == 422
    assert client.post(f"{W}/orders/9999/preview", headers=visitor).status_code == 404

    listed = client.get(f"{W}/simulator/orders", headers=visitor).json()
    assert any(o["id"] == order.id for o in listed) and any(o["customer_name"] for o in listed)
    assert all(
        o["customer_name"] is None for o in client.get(f"{W}/simulator/orders", headers=LUIS).json()
    )
    # una ruta real con «la mejor» guarda la heurística ganadora
    assert generate(client, order, heuristic="best")["heuristic"] != "best"


def test_start_route(client: TestClient, seeded: Session) -> None:
    order = new_order(seeded, ("PRD-0001", 2), ("PRD-0008", 1))
    route = generate(client, order, assigned_user_id=4)
    url = f"{W}/routes/{route['id']}/start"
    for who in (ANA, GERENTE, user_headers(7)):  # otra moza, sin permiso, visita
        assert client.post(url, headers=who).status_code == 403
    assert client.get(f"{W}/routes/{route['id']}", headers=LUIS).json()["status"] == "GENERADA"
    for who in (LUIS, LUIS, ENCARGADO):  # repetir no cambia nada
        assert client.post(url, headers=who).json()["status"] == "EN_CURSO"
    detail = client.get(f"{W}/routes/{route['id']}", headers=LUIS).json()
    indices = [s["waypoint_index"] for s in detail["stops"]]
    assert indices == sorted(indices) and indices[-1] < len(detail["waypoints"])

    for stop in detail["stops"]:
        assert confirm(client, detail, stop["seq"], stop["location_code"]).status_code == 200
    assert client.post(url, headers=LUIS).status_code == 409  # completada

    other = generate(client, new_order(seeded, ("PRD-0001", 1), ref="PED-9002"))
    newer = client.post(f"{W}/routes/{other['id']}/recalculate", headers=ENCARGADO).json()
    assert client.post(f"{W}/routes/{other['id']}/start", headers=ENCARGADO).status_code == 409
    client.patch(f"{W}/routes/{newer['id']}/status", json={"status": "ANULADA"}, headers=ENCARGADO)
    assert client.post(f"{W}/routes/{newer['id']}/start", headers=ENCARGADO).status_code == 409
