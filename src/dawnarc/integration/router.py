"""API para Hermes (docs/contrato_hermes.md). La rellena Pedidos.

La clave X-API-Key la exige main.py al montar este router (require_integration_key):
no hace falta repetirla en cada endpoint.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/integration", tags=["integración"])


@router.get("/catalog")
def catalog() -> list[dict[str, object]]:
    raise NotImplementedError("Lo implementa Pedidos")
