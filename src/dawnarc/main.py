"""Crea la app: routers de cada módulo, estáticos, landing en / y panel en /panel/."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from dawnarc import models, sessions
from dawnarc.auth import ACTIONS, is_visitor, require_integration_key
from dawnarc.config import settings
from dawnarc.dashboard.router import router as dashboard_router
from dawnarc.db import Base, SessionLocal, engine, get_session
from dawnarc.errors import install_error_handlers
from dawnarc.integration.router import router as integration_router
from dawnarc.models import Role
from dawnarc.orders.router import router as orders_router
from dawnarc.warehouse.router import router as warehouse_router

STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        if session.scalar(select(models.User.id).limit(1)) is None:
            from dawnarc.seed import seed  # BD recién creada (p. ej. primer arranque en Docker)

            seed(session)
    yield


def create_app(*, use_lifespan: bool = True) -> FastAPI:
    app = FastAPI(
        title="DawnArc · demo",
        lifespan=lifespan if use_lifespan else None,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    install_error_handlers(app)
    app.middleware("http")(sessions.session_gate)
    app.include_router(sessions.router)

    app.include_router(orders_router)
    app.include_router(dashboard_router)
    app.include_router(warehouse_router)
    app.include_router(integration_router, dependencies=[Depends(require_integration_key)])

    @app.get("/api/health", tags=["núcleo"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/public/config", tags=["núcleo"])
    def public_config() -> dict[str, str]:
        return {"telegram_bot": settings.telegram_bot}

    @app.get("/api/users", tags=["núcleo"])
    def users(
        request: Request,
        session: Annotated[Session, Depends(get_session)],
    ) -> list[dict[str, object]]:
        query = select(models.User).order_by(models.User.id)
        if is_visitor(request):
            query = query.where(models.User.role == Role.VISITANTE)
        return [
            {"id": u.id, "name": u.name, "role": u.role,
             "permissions": sorted(a for a, roles in ACTIONS.items() if u.role in roles)}
            for u in session.scalars(query)
        ]  # fmt: skip

    @app.get("/", include_in_schema=False)
    def landing() -> Response:
        index = STATIC / "landing" / "index.html"
        if index.exists():
            return FileResponse(index)
        return HTMLResponse('<h1>DawnArc</h1><p><a href="/panel/">Abrir el panel</a></p>')

    @app.get("/login", include_in_schema=False)
    def login_page() -> Response:
        index = STATIC / "login" / "index.html"
        if index.exists():
            return FileResponse(index)
        return HTMLResponse("<h1>DawnArc</h1><p>Página de inicio de sesión en preparación.</p>")

    @app.get("/demo", include_in_schema=False)
    def demo_page() -> Response:
        index = STATIC / "demo" / "index.html"
        if index.exists():
            return FileResponse(index)
        return HTMLResponse("<h1>DawnArc</h1><p>Demo interactiva en preparación.</p>")

    @app.get("/panel", include_in_schema=False)
    def panel_redirect() -> RedirectResponse:
        return RedirectResponse("/panel/")

    app.mount("/panel", StaticFiles(directory=STATIC / "panel", html=True), name="panel")
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


app = create_app()
