"""Entradas de la API de almacén (validación estricta)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class MovementIn(_Input):
    product_id: int = Field(ge=1, le=2**31)
    location_id: int = Field(ge=1, le=2**31)
    quantity: int = Field(ge=-999, le=999)
    reason: Literal["ENTRADA", "AJUSTE"]
    note: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _sign(self) -> MovementIn:
        if self.quantity == 0:
            raise ValueError("La cantidad no puede ser 0.")
        if self.reason == "ENTRADA" and self.quantity < 0:
            raise ValueError("Una entrada debe ser positiva; para restar usa un ajuste.")
        return self


class RouteIn(_Input):
    heuristic: str | None = Field(default=None, max_length=20)
    assigned_user_id: int | None = Field(default=None, ge=1, le=2**31)


class RecalculateIn(_Input):
    heuristic: str | None = Field(default=None, max_length=20)


class PreviewIn(_Input):
    heuristic: str | None = Field(default=None, max_length=20)


class RouteStatusIn(_Input):
    status: Literal["ANULADA"]


class ConfirmIn(_Input):
    scanned_code: str = Field(min_length=1, max_length=32)
