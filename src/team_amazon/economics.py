"""Deterministic per-item economics from explicitly supplied amounts.

This module deliberately does not perform FX conversion, infer taxes/fees, or
claim profit.  It is suitable for a reviewable calculation before any Ads or
listing decision is made.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Literal, Mapping

from pydantic import BaseModel, ConfigDict, field_validator


MAX_AMOUNT = Decimal("1000000000")
MAX_AMOUNT_TEXT_LENGTH = 64
MAX_DECIMAL_PLACES = 6
_MONEY_FIELDS = ("price", "unit_cost", "fees", "shipping", "taxes", "packaging")


class EconomicInputs(BaseModel):
    """Explicit, same-currency per-item inputs; missing costs are invalid."""

    model_config = ConfigDict(extra="forbid")

    price: Decimal
    unit_cost: Decimal
    fees: Decimal
    shipping: Decimal
    taxes: Decimal
    packaging: Decimal
    currency: Literal["USD", "BRL"]
    observed_on: date
    valid_until: date | None = None
    unit: Literal["per_item"] = "per_item"
    missing_costs: tuple[Literal["unit_cost", "fees", "shipping", "taxes", "packaging"], ...] = ()

    @field_validator("missing_costs")
    @classmethod
    def _unique_missing_costs(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(value)) != len(value):
            raise ValueError("missing_costs_duplicate")
        return value

    @field_validator(*_MONEY_FIELDS, mode="before")
    @classmethod
    def _finite_decimal(cls, value: Any) -> Decimal:
        if isinstance(value, bool):
            raise ValueError("amount_must_be_decimal")
        try:
            raw = str(value)
            if len(raw) > MAX_AMOUNT_TEXT_LENGTH:
                raise ValueError("amount_text_too_long")
            amount = value if isinstance(value, Decimal) else Decimal(raw)
        except (InvalidOperation, TypeError, ValueError):
            if "raw" in locals() and len(raw) > MAX_AMOUNT_TEXT_LENGTH:
                raise ValueError("amount_text_too_long") from None
            raise ValueError("amount_must_be_decimal") from None
        if not amount.is_finite():
            raise ValueError("amount_must_be_finite")
        if amount.as_tuple().exponent < -MAX_DECIMAL_PLACES:
            raise ValueError("amount_precision_too_high")
        if amount < 0:
            raise ValueError("amount_must_be_non_negative")
        if amount > MAX_AMOUNT:
            raise ValueError("amount_too_large")
        return amount


def _decimal_text(value: Decimal) -> str:
    """Serialize Decimal without float conversion or exponent notation."""
    return format(value, "f")


def calculate_economics(inputs: EconomicInputs | Mapping[str, Any]) -> dict[str, Any]:
    """Calculate declared per-item contribution as exact decimal strings."""
    data = inputs if isinstance(inputs, EconomicInputs) else EconomicInputs.model_validate(inputs)
    total_cost = data.unit_cost + data.fees + data.shipping + data.taxes + data.packaging
    contribution = data.price - total_cost
    contribution_pct = None if data.price == 0 else (contribution / data.price * Decimal("100"))
    break_even_acos = (
        contribution / data.price * Decimal("100")
        if data.price > 0 and contribution > 0
        else None
    )
    missing_costs = list(data.missing_costs)
    warnings = ["estimated_from_declared_costs_only", "not_a_profit_guarantee"]
    if missing_costs:
        warnings.append("missing_costs_explicitly_identified")
    return {
        "status": "estimated" if missing_costs else "calculated",
        "currency": data.currency,
        "unit": data.unit,
        "observed_on": data.observed_on.isoformat(),
        "valid_until": None if data.valid_until is None else data.valid_until.isoformat(),
        "total_reported_cost": _decimal_text(total_cost),
        "unit_contribution": _decimal_text(contribution),
        "contribution_pct": None if contribution_pct is None else _decimal_text(contribution_pct),
        "break_even_acos_pct": None if break_even_acos is None else _decimal_text(break_even_acos),
        "missing_costs": missing_costs,
        "warnings": warnings,
    }


__all__ = [
    "EconomicInputs", "MAX_AMOUNT", "MAX_AMOUNT_TEXT_LENGTH",
    "MAX_DECIMAL_PLACES", "calculate_economics",
]
