"""Inicio de sesión del panel: cuentas, cookie firmada, cuenta de visita y límite de intentos."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from dawnarc import sessions
from dawnarc.config import settings
from dawnarc.passwords import hash_password, verify_password

ORDER = {"customer_id": 1, "lines": [{"product_id": 1, "quantity": 1}]}


@pytest.fixture
def accounts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "panel_user", "equipo")
    monkeypatch.setattr(settings, "panel_hash", hash_password("clave-equipo"))
    monkeypatch.setattr(settings, "visitor_account", "demo")
    monkeypatch.setattr(settings, "visitor_hash", hash_password("clave-demo"))
    monkeypatch.setattr(settings, "session_secret", "secreto-de-prueba")
    sessions._failures.clear()


def login(client: TestClient, user: str, password: str):
    return client.post("/api/login", json={"username": user, "password": password})


def test_password_hash_roundtrip() -> None:
    stored = hash_password("Dawnarc2026")
    assert stored.startswith("scrypt:") and "$" not in stored
    assert verify_password("Dawnarc2026", stored)
    assert not verify_password("dawnarc2026", stored)
    assert not verify_password("x", "basura") and not verify_password("x", "$2a$14$abc")


def test_without_session_panel_redirects_and_api_refuses(
    client: TestClient, seeded: Session, accounts: None
) -> None:
    res = client.get("/panel/", follow_redirects=False)
    assert res.status_code == 303 and res.headers["location"] == "/login?next=/panel/"
    res = client.get("/api/orders", headers={"X-User-Id": "1"})
    assert res.status_code == 401 and res.json()["code"] == "NO_AUTENTICADO"
    assert client.get("/api/session").status_code == 401
    # Lo público sigue abierto.
    for path in ("/", "/login", "/api/health", "/api/public/config", "/static/panel/styles.css"):
        assert client.get(path).status_code in (200, 404), path
    assert client.get("/login").status_code == 200


def test_team_login_logout(client: TestClient, seeded: Session, accounts: None) -> None:
    assert login(client, "equipo", "mal").json()["code"] == "CREDENCIALES_INCORRECTAS"
    assert login(client, "nadie", "clave-equipo").status_code == 401
    res = login(client, "equipo", "clave-equipo")
    assert res.status_code == 204
    cookie = res.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert client.get("/api/session").json() == {"account": "equipo", "visitor": False}
    assert len(client.get("/api/users").json()) == 7
    assert client.post("/api/orders", json=ORDER, headers={"X-User-Id": "1"}).status_code == 201
    assert client.post("/api/logout").status_code == 204
    client.cookies.clear()
    assert client.get("/api/users").status_code == 401


def test_visitor_is_read_only_and_cannot_pick_another_user(
    client: TestClient, seeded: Session, accounts: None
) -> None:
    assert login(client, "demo", "clave-demo").status_code == 204
    visit = {"X-User-Id": "1"}  # pide ser Antonio: no cuela
    assert client.get("/api/session").json() == {"account": "demo", "visitor": True}
    users = client.get("/api/users", headers=visit).json()
    assert [(u["name"], u["role"]) for u in users] == [("Visitante", "VISITANTE")]
    assert client.get("/api/orders", headers=visit).status_code == 200
    assert client.get("/api/warehouse/routes/1", headers=visit).status_code == 200
    assert client.post("/api/orders", json=ORDER, headers=visit).status_code == 403
    move = {"product_id": 1, "location_id": 1, "quantity": 5, "reason": "ENTRADA"}
    assert client.post("/api/warehouse/movements", json=move, headers=visit).status_code == 403
    # Una cabecera inventada no cambia de cuenta.
    spoof = {"X-User-Id": "1", "X-Panel-Account": "equipo"}
    assert client.post("/api/orders", json=ORDER, headers=spoof).status_code == 403


def test_tampered_or_stale_cookie_is_rejected(
    client: TestClient, seeded: Session, accounts: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    good = sessions.make_cookie("demo")
    account, expires, signature = good.split("|")
    for bad in (f"equipo|{expires}|{signature}", f"{account}|{int(expires) + 1}|{signature}", "x"):
        client.cookies.set(sessions.COOKIE, bad)
        assert client.get("/api/session").status_code == 401, bad
    # Cambiar la contraseña invalida las sesiones abiertas.
    client.cookies.set(sessions.COOKIE, good)
    assert client.get("/api/session").status_code == 200
    monkeypatch.setattr(settings, "visitor_hash", hash_password("otra"))
    assert client.get("/api/session").status_code == 401


def test_too_many_failures_lock_the_ip(client: TestClient, seeded: Session, accounts: None) -> None:
    for _ in range(sessions.MAX_FAILURES):
        assert login(client, "equipo", "mal").status_code == 401
    res = login(client, "equipo", "clave-equipo")  # ni con la buena, hasta que pase la ventana
    assert res.status_code == 429 and res.json()["code"] == "DEMASIADOS_INTENTOS"
