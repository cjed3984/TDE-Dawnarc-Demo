"""Errores de dominio y respuestas de error uniformes: {"detail": "...", "code": "..."}."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class DomainError(Exception):
    """Error de negocio con código estable y mensaje en español para la persona usuaria."""

    def __init__(self, code: str, detail: str = "", status: int = 409) -> None:
        super().__init__(detail or code)
        self.code = code
        self.detail = detail or code
        self.status = status


_HTTP_CODES = {
    401: ("NO_AUTORIZADO", "Falta la identificación o no es válida."),
    403: ("SIN_PERMISO", "No tienes permiso para hacer esto."),
    404: ("NO_ENCONTRADO", "No existe."),
    405: ("METODO_NO_PERMITIDO", "Esta operación no está permitida."),
}


def _error(status: int, code: str, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": detail, "code": code})


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain(_: Request, exc: DomainError) -> JSONResponse:
        return _error(exc.status, exc.code, exc.detail)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        parts = []
        for err in exc.errors():
            loc = ".".join(str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path"))
            parts.append(f"{loc}: {err.get('msg', '')}" if loc else str(err.get("msg", "")))
        return _error(422, "DATOS_INVALIDOS", "Datos no válidos. " + "; ".join(parts))

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code, default = _HTTP_CODES.get(exc.status_code, ("ERROR", "Error"))
        detail = exc.detail if isinstance(exc.detail, str) and exc.detail else default
        if detail in ("Not Found", "Method Not Allowed"):
            detail = default
        return _error(exc.status_code, code, detail)
