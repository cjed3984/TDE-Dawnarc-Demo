"""Entradas validadas del panel y de la integración."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from dawnarc.models import OrderStatus

Text200 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Quantity = Annotated[int, Field(strict=True, ge=1, le=999)]
Id = Annotated[int, Field(ge=1, le=2**31)]
PHONE_PATTERN = r"^[0-9]{8,15}$"
Phone = Annotated[str, StringConstraints(pattern=PHONE_PATTERN)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IntegrationLine(BaseModel):
    product_code: Annotated[str, StringConstraints(max_length=32)] | None = None
    product_text: Text200
    quantity: Quantity
    confidence: Annotated[float, Field(ge=0, le=1)] | None = None


class IntegrationOrder(BaseModel):
    # Sin extra="forbid": un campo de más que añada Hermes no debe perder el pedido.
    external_id: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    customer_phone: Phone
    customer_name: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None
    ) = None
    raw_text: Annotated[str, StringConstraints(min_length=1, max_length=2000)]
    needs_review: bool = False
    lines: Annotated[list[IntegrationLine], Field(min_length=1, max_length=50)]


class PanelLine(_Strict):
    product_id: Id
    quantity: Quantity


Lines = Annotated[list[PanelLine], Field(min_length=1, max_length=50)]


class ManualOrder(_Strict):
    customer_id: Id
    lines: Lines


class ReplaceLines(_Strict):
    lines: Lines


class StatusChange(_Strict):
    status: OrderStatus
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None
