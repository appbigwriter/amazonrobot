"""Read-only offer, inventory, capacity and logistics readiness (SPEC-32/18)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any


class OfferReadinessError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OfferReadinessError(code)
    return value.strip()


def _number(value: Any, code: str, *, allow_none: bool = False) -> Decimal | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool):
        raise OfferReadinessError(code)
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise OfferReadinessError(code) from None
    if not result.is_finite() or result < 0:
        raise OfferReadinessError(code)
    return result


def assess_offer(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Assess observed offer conditions without equating missing data to zero."""
    if not isinstance(facts, Mapping):
        raise OfferReadinessError("facts_required")
    offer_id = _text(facts.get("offer_id"), "offer_id_required")
    marketplace_id = _text(facts.get("marketplace_id"), "marketplace_id_required")
    observed_at = _text(facts.get("observed_at"), "observed_at_required")
    try:
        datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError:
        raise OfferReadinessError("observed_at_invalid") from None
    availability = facts.get("availability", "unknown")
    if availability not in {"available", "unavailable", "unknown"}:
        raise OfferReadinessError("availability_invalid")
    missing: list[str] = []
    constraints: list[str] = []
    stock = facts.get("stock")
    if not isinstance(stock, Mapping):
        missing.append("stock")
        stock = {}
    stock_status = stock.get("status", "unknown")
    if stock_status not in {"observed", "zero", "unknown"}:
        raise OfferReadinessError("stock_status_invalid")
    stock_units = _number(stock.get("units"), "stock_units_invalid", allow_none=True)
    if stock_status == "observed" and stock_units is None:
        missing.append("stock_units")
    if stock_status == "zero" and stock_units not in {None, Decimal("0")}:
        raise OfferReadinessError("zero_stock_value_invalid")
    if stock_status == "unknown":
        missing.append("stock_unknown")
    elif stock_status == "zero":
        constraints.append("stock_zero")
    capacity = facts.get("capacity")
    if not isinstance(capacity, Mapping):
        missing.append("capacity")
        capacity = {}
    capacity_units = _number(capacity.get("units_per_period"), "capacity_units_invalid", allow_none=True)
    if capacity_units is None:
        missing.append("capacity_units")
    capacity_period = capacity.get("period")
    if not isinstance(capacity_period, str) or not capacity_period.strip():
        missing.append("capacity_period")
    capacity_source = capacity.get("source_ref")
    if not isinstance(capacity_source, str) or not capacity_source.strip():
        missing.append("capacity_source")
    delivery = facts.get("delivery_context")
    if not isinstance(delivery, Mapping):
        missing.append("delivery_context")
        delivery = {}
    region = delivery.get("region")
    if not isinstance(region, str) or not region.strip():
        missing.append("delivery_region")
    shipping_cost = _number(delivery.get("shipping_cost"), "shipping_cost_invalid", allow_none=True)
    promise = delivery.get("promise")
    if shipping_cost is None:
        missing.append("shipping_cost")
    if promise is None:
        missing.append("delivery_promise")
    if availability == "unavailable":
        status = "not_recommended"
    elif constraints or missing:
        status = "constrained" if constraints and not missing else "pending"
    else:
        status = "ready"
    return {"status": status, "offer_id": offer_id, "marketplace_id": marketplace_id,
            "observed_at": observed_at, "availability": availability,
            "stock": {"status": stock_status, "units": stock_units},
            "capacity": {"units_per_period": capacity_units, "period": capacity_period, "source_ref": capacity_source},
            "delivery_context": {"region": region, "shipping_cost": shipping_cost, "promise": promise},
            "constraints": list(dict.fromkeys(constraints)), "missing_data": list(dict.fromkeys(missing)),
            "external_mutation": "not_executed"}


def compare_logistics(options: Sequence[Mapping[str, Any]], *, personalization_required: bool = False) -> dict[str, Any]:
    """Compare supplied modes, excluding incompatible options instead of ranking them."""
    if not isinstance(options, (list, tuple)) or not options:
        raise OfferReadinessError("logistics_options_required")
    normalized: list[dict[str, Any]] = []
    missing: list[str] = []
    for option in options:
        if not isinstance(option, Mapping):
            raise OfferReadinessError("logistics_option_invalid")
        option_id = _text(option.get("id"), "logistics_option_id_required")
        shipping_cost = _number(option.get("shipping_cost"), "shipping_cost_invalid", allow_none=True)
        promise_days = _number(option.get("promise_days"), "promise_days_invalid", allow_none=True)
        source_ref = option.get("source_ref")
        option_missing: list[str] = []
        if shipping_cost is None:
            option_missing.append(f"shipping_cost:{option_id}")
        if promise_days is None:
            option_missing.append(f"promise_days:{option_id}")
        if not isinstance(source_ref, str) or not source_ref.strip():
            option_missing.append(f"source:{option_id}")
        missing.extend(option_missing)
        compatible = option.get("compatible_with_custom", True)
        if not isinstance(compatible, bool):
            raise OfferReadinessError("custom_compatibility_invalid")
        status = "excluded" if personalization_required and not compatible else "available" if not option_missing else "pending"
        normalized.append({"id": option_id, "mode": option.get("mode"), "shipping_cost": shipping_cost,
                           "promise_days": promise_days, "source_ref": source_ref,
                           "compatible_with_custom": compatible, "status": status})
    eligible = [item for item in normalized if item["status"] == "available"]
    eligible.sort(key=lambda item: (item["promise_days"], item["shipping_cost"]))
    return {"status": "ready" if eligible else "pending", "options": normalized,
            "recommended_option_id": eligible[0]["id"] if eligible else None,
            "missing_data": list(dict.fromkeys(missing)), "external_mutation": "not_executed"}


def propose_operational_limits(assessment: Mapping[str, Any], *, demand_units: Any) -> dict[str, Any]:
    """Expose separate stock/capacity limits; never invent a combined promise."""
    if not isinstance(assessment, Mapping):
        raise OfferReadinessError("assessment_required")
    demand = _number(demand_units, "demand_units_invalid")
    if assessment.get("status") not in {"ready", "constrained"}:
        return {"status": "pending", "reason": "offer_conditions_incomplete", "limits": None,
                "external_mutation": "not_executed"}
    stock = assessment.get("stock", {})
    capacity = assessment.get("capacity", {})
    stock_units = stock.get("units") if isinstance(stock, Mapping) else None
    capacity_units = capacity.get("units_per_period") if isinstance(capacity, Mapping) else None
    if stock_units is None or capacity_units is None:
        return {"status": "pending", "reason": "stock_or_capacity_unknown", "limits": None,
                "external_mutation": "not_executed"}
    stock_value = _number(stock_units, "stock_units_invalid")
    capacity_value = _number(capacity_units, "capacity_units_invalid")
    return {"status": "constrained" if demand > min(stock_value, capacity_value) else "within_observed_limits",
            "demand_units": demand, "limits": {"stock_units": stock_value, "capacity_units_per_period": capacity_value,
                                                 "binding": "stock" if stock_value <= capacity_value else "capacity"},
            "external_mutation": "not_executed"}


__all__ = ["OfferReadinessError", "assess_offer", "compare_logistics", "propose_operational_limits"]
