"""Usuario simulado (X-User-Id, tras el basic_auth de Caddy), permisos y clave de Hermes."""

from __future__ import annotations

import hmac
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from dawnarc.config import settings
from dawnarc.db import get_session
from dawnarc.models import Role, User
from dawnarc.sessions import is_visitor_account

ALL = frozenset(Role)
STAFF = frozenset({Role.GERENTE, Role.GESTOR_ALMACEN, Role.ENCARGADO})
WATCHERS = STAFF | {Role.VISITANTE}  # ven pedidos y resumen; el mozo trabaja desde «Mis rutas»

# Tabla ACTION → roles. Cada módulo añade sus acciones en su bloque; nada de `if role == ...`.
ACTIONS: dict[str, frozenset[Role]] = {
    # --- Núcleo ---
    "admin.seed": frozenset({Role.GERENTE}),
    # --- Pedidos ---
    "orders.view": WATCHERS,
    "orders.create": STAFF,
    "orders.review": STAFF,
    "orders.update_status": STAFF,
    "registrations.view": WATCHERS,
    "registrations.review": frozenset({Role.GERENTE, Role.ENCARGADO}),
    # --- Almacén ---
    "warehouse.view": ALL,  # plano y rutas: el mozo los necesita
    "stock.view": WATCHERS,
    "routes.generate": STAFF,  # generar, recalcular y anular
    "routes.compare": STAFF,
    "routes.view_all": WATCHERS,  # el mozo solo ve las suyas (lo comprueba el servicio)
    "routes.confirm_stop": frozenset({Role.ENCARGADO, Role.MOZO}),  # mozo: solo las asignadas
    "stock.adjust": frozenset({Role.GERENTE, Role.GESTOR_ALMACEN}),
}


def is_visitor(request: Request) -> bool:
    """¿Se entró con la cuenta de visita? (El middleware de sesiones la lee de la cookie.)"""
    return is_visitor_account(getattr(request.state, "account", None))


def current_user(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    x_user_id: Annotated[str | None, Header()] = None,
) -> User:
    if is_visitor(request):  # la cuenta de visita no puede elegir otro usuario
        visitor = session.scalar(select(User).where(User.role == Role.VISITANTE).limit(1))
        if visitor is None:
            raise HTTPException(401, "No existe el usuario de visita.")
        return visitor
    if not x_user_id or not x_user_id.isdigit():
        raise HTTPException(401, "Elige un usuario en el selector (falta X-User-Id).")
    user = session.get(User, int(x_user_id))
    if user is None:
        raise HTTPException(401, "El usuario elegido no existe.")
    return user


def can(user: User, action: str) -> bool:
    return user.role in ACTIONS[action]


def require(action: str) -> Callable[..., User]:
    """Dependencia: `user: User = Depends(require("orders.review"))`."""
    if action not in ACTIONS:
        raise KeyError(f"Acción desconocida: {action}")

    def _dep(user: Annotated[User, Depends(current_user)]) -> User:
        if not can(user, action):
            raise HTTPException(403, "Tu rol no tiene permiso para esta acción.")
        return user

    return _dep


def require_integration_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    """Hermes envía X-API-Key. Sin clave configurada en el servidor, se rechaza todo."""
    expected = settings.integration_key
    if (
        not expected
        or not x_api_key
        or not hmac.compare_digest(x_api_key.encode(), expected.encode())
    ):
        raise HTTPException(401, "Clave de integración ausente o incorrecta.")
