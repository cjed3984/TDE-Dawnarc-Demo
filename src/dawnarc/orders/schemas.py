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


class _HermesOrder(BaseModel):
    # Sin extra="forbid": un campo de más que añada Hermes no debe perder el pedido.
    raw_text: Annotated[str, StringConstraints(min_length=1, max_length=2000)]
    needs_review: bool = False
    lines: Annotated[list[IntegrationLine], Field(min_length=1, max_length=50)]


ExternalId = Annotated[str, StringConstraints(min_length=1, max_length=128)]


class IntegrationOrder(_HermesOrder):
    external_id: ExternalId
    customer_phone: Phone
    customer_name: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None
    ) = None


class TelegramOrder(_HermesOrder):
    # Sin teléfono ni nombre: el cliente es el asociado a la cuenta.
    external_id: ExternalId | None = None


def _text(low: int, high: int) -> type[str]:
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=low, max_length=high)]


class RegistrationForm(BaseModel):
    business_name: _text(2, 120)
    tax_id: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z][0-9]{7}[0-9A-Za-z]$"
        ),
    ]
    address: _text(5, 200)
    city: _text(2, 80)
    contact_name: _text(2, 120)
    phone: Phone
    telegram_name: _text(0, 120) | None = None


class Approval(_Strict):
    customer_id: Id | None = None


class Rejection(_Strict):
    reason: _text(1, 300)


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
