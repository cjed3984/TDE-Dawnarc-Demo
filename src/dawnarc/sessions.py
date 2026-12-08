"""Inicio de sesión del panel: dos cuentas (equipo y visita), cookie firmada y límite de intentos.

Sustituye al basic_auth de Caddy. Si no hay ninguna cuenta configurada (desarrollo y pruebas), el
panel queda abierto como antes; en Docker, compose exige las dos cuentas.
"""

from __future__ import annotations

import hmac
import logging
import secrets
import time
from collections import deque
from urllib.parse import quote

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from dawnarc.config import settings
from dawnarc.passwords import verify_password

COOKIE = "dawnarc_session"
MAX_AGE = 12 * 3600
MAX_FAILURES, WINDOW = 5, 600  # 5 fallos por IP en 10 minutos → 429
# Rutas que no piden sesión dentro de /api (la integración tiene su propia clave).
PUBLIC_API = ("/api/health", "/api/public/", "/api/integration/", "/api/login", "/api/logout")

log = logging.getLogger(__name__)
_failures: dict[str, deque[float]] = {}
# Sin secreto configurado, uno aleatorio por proceso: las sesiones caducan al reiniciar.
_fallback_secret = secrets.token_hex(32)

router = APIRouter(tags=["núcleo"])


def accounts() -> dict[str, str]:
    """Cuenta → hash de su contraseña. Vacío: inicio de sesión desactivado."""
    pairs = [
        (settings.panel_user, settings.panel_hash),
        (settings.visitor_account, settings.visitor_hash),
    ]
    return {user: hashed for user, hashed in pairs if user and hashed}


def enabled() -> bool:
    return bool(accounts())


def _sign(account: str, expires: int, stored_hash: str) -> str:
    # El hash entra en la firma: al cambiar la contraseña caducan las sesiones abiertas.
    secret = (settings.session_secret or _fallback_secret).encode()
    return hmac.new(secret, f"{account}|{expires}|{stored_hash}".encode(), "sha256").hexdigest()


def make_cookie(account: str) -> str:
    expires = int(time.time()) + MAX_AGE
    return f"{account}|{expires}|{_sign(account, expires, accounts()[account])}"


def read_cookie(value: str | None) -> str | None:
    """La cuenta de una cookie válida y vigente, o None."""
    try:
        account, expires_s, signature = (value or "").split("|")
        expires = int(expires_s)
    except ValueError:
        return None
    stored = accounts().get(account)
    if stored is None or expires < time.time():
        return None
    return account if hmac.compare_digest(signature, _sign(account, expires, stored)) else None


def is_protected(path: str) -> bool:
    if path == "/panel" or path.startswith("/panel/"):
        return True
    return path.startswith("/api/") and not path.startswith(PUBLIC_API)


async def session_gate(request: Request, call_next):  # type: ignore[no-untyped-def]
    """Middleware: guarda la cuenta en request.state.account y corta lo protegido sin sesión."""
    request.state.account = None
    if not enabled():
        return await call_next(request)
    request.state.account = read_cookie(request.cookies.get(COOKIE))
    if request.state.account is None and is_protected(request.url.path):
        if request.url.path.startswith("/api/"):
            body = {"code": "NO_AUTENTICADO", "detail": "Inicia sesión para continuar."}
            return JSONResponse(body, status_code=401)
        # El navegador conserva el #hash al seguir la redirección; login.js lo añade a next.
        return RedirectResponse(f"/login?next={quote(request.url.path)}", status_code=303)
    return await call_next(request)


def _client_ip(request: Request) -> str:
    # Caddy fija X-Forwarded-For con la IP real (no se fía de la que mande el cliente).
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "?")


def _too_many(ip: str) -> bool:
    attempts = _failures.get(ip)
    if attempts is None:
        return False
    while attempts and attempts[0] < time.time() - WINDOW:
        attempts.popleft()
    return len(attempts) >= MAX_FAILURES


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


@router.post("/api/login", status_code=204)
def login(body: LoginIn, request: Request) -> Response:
    ip = _client_ip(request)
    if _too_many(ip):
        detail = "Demasiados intentos fallidos. Espera unos minutos y vuelve a probar."
        return JSONResponse({"code": "DEMASIADOS_INTENTOS", "detail": detail}, status_code=429)
    stored = accounts().get(body.username)
    # Se calcula el hash aunque la cuenta no exista, para no delatar qué usuarios hay por el tiempo.
    ok = verify_password(body.password, stored or "scrypt:00:00") and stored is not None
    if not ok:
        # shortcut: contador en memoria de un solo proceso; con varios procesos, a la base de datos.
        if len(_failures) > 10_000:
            _failures.clear()
        _failures.setdefault(ip, deque()).append(time.time())
        log.warning("Inicio de sesión fallido desde %s", ip)
        detail = "Usuario o contraseña incorrectos."
        return JSONResponse({"code": "CREDENCIALES_INCORRECTAS", "detail": detail}, status_code=401)
    _failures.pop(ip, None)
    response = Response(status_code=204)
    secure = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    response.set_cookie(
        COOKIE, make_cookie(body.username), max_age=MAX_AGE, httponly=True, secure=secure,
        samesite="strict", path="/",
    )  # fmt: skip
    return response


@router.post("/api/logout", status_code=204)
def logout() -> Response:
    response = Response(status_code=204)
    response.delete_cookie(COOKIE, path="/")
    return response


@router.get("/api/session")
def session_info(request: Request) -> dict[str, object]:
    account = request.state.account
    return {"account": account, "visitor": is_visitor_account(account)}


def is_visitor_account(account: str | None) -> bool:
    return settings.visitor_account is not None and account == settings.visitor_account
