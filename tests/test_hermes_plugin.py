"""Plugin de Hermes: la identidad sale de la sesión y falla cerrado."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
import types
from pathlib import Path
from typing import Any

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "integracion_hermes" / "plugin" / "dawnarc"
SESSION: dict[str, str] = {}


@pytest.fixture
def plugin(monkeypatch: pytest.MonkeyPatch) -> Any:
    # Hermes da get_session_env; aquí lo imitamos con un diccionario.
    fake = types.ModuleType("gateway.session_context")
    fake.get_session_env = lambda name, default="": SESSION.get(name, default)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "gateway", types.ModuleType("gateway"))
    monkeypatch.setitem(sys.modules, "gateway.session_context", fake)
    secrets = types.ModuleType("agent.secret_scope")  # en Hermes, la clave del perfil activo
    secrets.get_secret = lambda name, default=None: os.environ.get(name, default)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "agent", types.ModuleType("agent"))
    monkeypatch.setitem(sys.modules, "agent.secret_scope", secrets)
    monkeypatch.setenv("DAWNARC_INTEGRATION_KEY", "clave")
    spec = importlib.util.spec_from_file_location("dawnarc_plugin", PLUGIN / "__init__.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    SESSION.clear()
    SESSION.update(
        HERMES_SESSION_PLATFORM="telegram",
        HERMES_SESSION_ACTOR_ID="111222333",
        HERMES_SESSION_CHAT_ID="111222333",
        HERMES_SESSION_ACTOR_NAME="Lucía",
    )
    return module


def capture(plugin: Any, monkeypatch: pytest.MonkeyPatch, status: int = 200, payload: Any = None):
    calls: list[tuple[str, str, Any, dict[str, str]]] = []

    def fake_send(method: str, path: str, body: Any, headers: dict[str, str]):
        calls.append((method, path, body, headers))
        return status, payload if payload is not None else {"status": "VERIFICADO"}

    monkeypatch.setattr(plugin, "_send", fake_send)
    return calls


def test_identity_comes_from_the_session_not_from_the_model(
    plugin: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = capture(plugin, monkeypatch, 201)
    args = {"raw_text": "3 aguas", "lines": [{"product_text": "agua", "quantity": 3}],
            "telegram_user_id": "999", "customer_phone": "34600000002"}  # fmt: skip
    result = json.loads(plugin.place_order(args, telegram_user_id="999"))
    assert result["ok"] is True
    method, path, body, headers = calls[0]
    assert (method, path) == ("POST", "/telegram/orders")
    assert headers["X-Telegram-User-Id"] == "111222333" and headers["X-API-Key"] == "clave"
    assert "telegram_user_id" not in body and "customer_phone" not in body
    plugin.register_business({"business_name": "Bar", "telegram_name": "Otro"})
    assert calls[1][2]["telegram_name"] == "Lucía"  # el nombre también sale de la sesión


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"HERMES_SESSION_PLATFORM": "cli"}, "SOLO_TELEGRAM"),
        ({"HERMES_SESSION_ACTOR_ID": ""}, "SIN_USUARIO"),  # turno sin una persona concreta
        ({"HERMES_SESSION_ACTOR_ID": "12a"}, "SIN_USUARIO"),
        ({"HERMES_SESSION_CHAT_ID": "-100555"}, "CHAT_NO_PRIVADO"),  # un grupo
    ],
)
def test_fails_closed_outside_a_private_telegram_chat(
    plugin: Any, monkeypatch: pytest.MonkeyPatch, change: dict[str, str], code: str
) -> None:
    calls = capture(plugin, monkeypatch)
    SESSION.update(change)
    for tool in (plugin.my_account, plugin.catalog, plugin.order_status):
        result = json.loads(tool({}))
        assert result["ok"] is False and result["code"] == code and result["what_to_do"]
    assert calls == []  # no llega a llamar a la API


def test_api_errors_are_explained_to_the_model(
    plugin: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    detail = "Primero tienes que darte de alta."
    capture(plugin, monkeypatch, 403, {"code": "CLIENTE_NO_VERIFICADO", "detail": detail})
    result = json.loads(plugin.order_status({"reference": "PED-0001"}))
    assert result["code"] == "CLIENTE_NO_VERIFICADO" and result["detail"] == detail
    assert "dawnarc_my_account" in result["what_to_do"]
    capture(plugin, monkeypatch, 401, {"code": "X", "detail": "clave"})
    assert json.loads(plugin.my_account({}))["code"] == "CONFIGURACION"

    def down(*_: Any) -> Any:
        raise OSError("connection refused")

    monkeypatch.setattr(plugin, "_send", down)
    assert json.loads(plugin.catalog({}))["code"] == "API_NO_DISPONIBLE"
    monkeypatch.delenv("DAWNARC_INTEGRATION_KEY")
    assert json.loads(plugin.catalog({}))["code"] == "CONFIGURACION"


def test_registers_five_tools_without_identity_parameters(plugin: Any) -> None:
    registered: list[dict[str, Any]] = []
    plugin.register(types.SimpleNamespace(register_tool=lambda **kw: registered.append(kw)))
    assert not any(
        t.name == "dawnarc-avisos" for t in threading.enumerate()
    )  # fuera de la pasarela
    assert [r["name"] for r in registered] == list(plugin.TOOLS)
    for r in registered:
        params = r["schema"]["parameters"]["properties"]
        assert not {"telegram_user_id", "customer_phone", "api_key"} & set(params)
        assert r["toolset"] == "dawnarc" and r["default_platforms"] == ("telegram",)


def test_delivers_pending_notifications_and_acks_only_what_was_sent(
    plugin: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    pending = [
        {"id": 1, "telegram_user_id": "111", "text": "¡Listo!"},
        {"id": 2, "telegram_user_id": "222", "text": "No hemos podido…"},
    ]
    calls: list[tuple[str, str]] = []

    def fake_send(method: str, path: str, body: Any, headers: dict[str, str]):
        calls.append((method, path))
        assert headers["X-API-Key"] == "clave" and "X-Telegram-User-Id" not in headers
        return (200, pending) if method == "GET" else (204, None)

    sent_to: list[str] = []

    def fake_telegram(token: str, chat_id: str, text: str) -> bool:
        sent_to.append(chat_id)
        return chat_id == "111"  # el segundo falla (sin red): se reintentará

    monkeypatch.setattr(plugin, "_send", fake_send)
    monkeypatch.setattr(plugin, "_telegram_send", fake_telegram)
    assert plugin.deliver_pending() == 1
    assert sent_to == ["111", "222"]
    assert calls == [("GET", "/telegram/notifications"), ("POST", "/telegram/notifications/1/ack")]
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN")
    calls.clear()
    assert plugin.deliver_pending() == 0 and calls == []  # sin token, ni lo intenta


def test_wakes_the_agent_first_and_falls_back_to_a_direct_message(
    plugin: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    pending = [{"id": 7, "telegram_user_id": "111", "text": "Alta aprobada."}]
    acks: list[str] = []
    monkeypatch.setattr(
        plugin,
        "_send",
        lambda m, p, b, h: (200, pending) if m == "GET" else (acks.append(p), (204, None))[1],
    )
    direct: list[str] = []
    monkeypatch.setattr(plugin, "_telegram_send", lambda t, c, x: direct.append(c) or True)
    injected: list[tuple[str, dict]] = []

    class Ctx:
        accept = True

        def inject_message(self, content: str, *, origin: dict) -> bool:
            injected.append((content, origin))
            return self.accept

    plugin._CTX = Ctx()
    assert plugin.deliver_pending() == 1
    content, origin = injected[0]
    assert content.startswith("[Aviso del sistema DawnArc") and "Alta aprobada." in content
    assert origin == {"platform": "telegram", "chat_id": "111", "chat_type": "dm", "user_id": "111"}
    assert direct == [] and acks == ["/telegram/notifications/7/ack"]
    plugin._CTX.accept = False  # Hermes no lo acepta: mensaje directo
    assert plugin.deliver_pending() == 1 and direct == ["111"]
