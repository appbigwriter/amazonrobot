from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from team_amazon.economics import EconomicInputs, calculate_economics


def values(**overrides):
    base = {
        "price": "100.00",
        "unit_cost": "30.00",
        "fees": "10.00",
        "shipping": "5.00",
        "taxes": "2.00",
        "packaging": "3.00",
        "currency": "USD",
        "observed_on": "2026-12-08",
    }
    base.update(overrides)
    return base


def test_calculation_uses_declared_costs_and_serializes_decimals():
    result = calculate_economics(EconomicInputs.model_validate(values()))
    assert result["total_reported_cost"] == "50.00"
    assert result["unit_contribution"] == "50.00"
    assert result["contribution_pct"] == "50.0"
    assert result["break_even_acos_pct"] == "50.0"
    assert result["currency"] == "USD"
    assert result["observed_on"] == "2026-12-08"
    assert result["warnings"] == ["estimated_from_declared_costs_only", "not_a_profit_guarantee"]


def test_explicit_zero_is_valid_but_missing_packaging_is_rejected():
    result = calculate_economics(values(unit_cost="0", fees="0", shipping="0", taxes="0", packaging="0"))
    assert result["total_reported_cost"] == "0"
    assert result["unit_contribution"] == "100.00"
    missing = values()
    del missing["packaging"]
    with pytest.raises(ValidationError):
        EconomicInputs.model_validate(missing)


def test_zero_price_does_not_infer_percentages():
    result = calculate_economics(values(price="0", unit_cost="0"))
    assert result["contribution_pct"] is None
    assert result["break_even_acos_pct"] is None


@pytest.mark.parametrize("field,value", [
    ("price", "-0.01"),
    ("fees", "NaN"),
    ("shipping", "Infinity"),
    ("taxes", "1000000000.01"),
])
def test_amounts_are_finite_non_negative_and_bounded(field, value):
    with pytest.raises(ValidationError):
        EconomicInputs.model_validate(values(**{field: value}))


@pytest.mark.parametrize("value", ["0.0000001", "1e-7", Decimal("1e-1000000")])
def test_amount_precision_is_rejected_without_rounding(value):
    with pytest.raises(ValidationError, match="amount_precision_too_high"):
        EconomicInputs.model_validate(values(price=value))


@pytest.mark.parametrize("value", [True, "not-a-number", "1" * 65])
def test_invalid_amount_types_and_text_are_rejected(value):
    with pytest.raises(ValidationError):
        EconomicInputs.model_validate(values(price=value))


def test_currency_unit_and_extra_fields_are_strict():
    with pytest.raises(ValidationError):
        EconomicInputs.model_validate(values(currency="EUR"))
    with pytest.raises(ValidationError):
        EconomicInputs.model_validate(values(unit="per_order"))
    with pytest.raises(ValidationError):
        EconomicInputs.model_validate(values(untrusted="drop"))


def test_allowed_decimal_precision_is_not_converted_to_float():
    result = calculate_economics(values(
        price=Decimal("0.123456"),
        unit_cost=Decimal("0.000001"),
        fees=Decimal("0"), shipping=Decimal("0"), taxes=Decimal("0"), packaging=Decimal("0"),
    ))
    assert result["total_reported_cost"] == "0.000001"
    assert result["unit_contribution"] == "0.123455"


def test_missing_logistics_is_explicit_and_never_treated_as_zero_cost():
    result = calculate_economics(values(shipping="0", missing_costs=["shipping"]))
    assert result["status"] == "estimated"
    assert result["missing_costs"] == ["shipping"]
    assert "missing_costs_explicitly_identified" in result["warnings"]
