"""Fixtures comunes (núcleo): BD SQLite en memoria por prueba y cliente HTTP sobre ella."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from dawnarc import models  # noqa: F401  (registra todas las tablas)
from dawnarc.config import settings
from dawnarc.db import Base, get_session, make_engine
from dawnarc.main import create_app
from dawnarc.seed import seed

TEST_KEY = "clave-de-pruebas-0123456789abcdef"
SEED_NOW = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)


@pytest.fixture
def engine() -> Iterator[Engine]:
    eng = make_engine("sqlite://")
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as s:
        yield s


@pytest.fixture
def seeded(session: Session) -> Session:
    """Sesión con los datos de demostración (semilla 42, fecha fija)."""
    seed(session, 42, now=SEED_NOW)
    return session


@pytest.fixture
def client(engine: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Cliente HTTP con la BD de la prueba. Añade `seeded` a la prueba si necesitas datos."""
    monkeypatch.setattr(settings, "integration_key", TEST_KEY)
    # Sin cuentas: el panel queda abierto (las pruebas de inicio de sesión las configuran).
    for name in ("panel_hash", "visitor_hash"):
        monkeypatch.setattr(settings, name, "")
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def _session() -> Iterator[Session]:
        with factory() as s:
            yield s

    app = create_app(use_lifespan=False)
    app.dependency_overrides[get_session] = _session
    with TestClient(app) as c:
        yield c


def user_headers(user_id: int) -> dict[str, str]:
    return {"X-User-Id": str(user_id)}
