"""Review-only price/discount scenarios built on explicit economics (SPEC-33/18)."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any

from .economics import EconomicInputs, calculate_economics


class PricingScenarioError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _decimal(value: Any, code: str, *, allow_none: bool = False) -> Decimal | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool):
        raise PricingScenarioError(code)
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PricingScenarioError(code) from None
    if not result.is_finite() or result < 0:
        raise PricingScenarioError(code)
    return result


def _signed_decimal(value: Any, code: str) -> Decimal:
    """Parse a finite decimal that may be negative (e.g. contribution)."""
    if isinstance(value, bool):
        raise PricingScenarioError(code)
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PricingScenarioError(code) from None
    if not result.is_finite():
        raise PricingScenarioError(code)
    return result


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PricingScenarioError(code)
    return value.strip()


def simulate_price_scenarios(inputs: EconomicInputs | Mapping[str, Any], scenarios: list[Mapping[str, Any]], *,
                             cost_version: str, evidence_refs: list[str]) -> dict[str, Any]:
    """Calculate comparable scenarios with explicit assumptions and provenance."""
    try:
        base = inputs if isinstance(inputs, EconomicInputs) else EconomicInputs.model_validate(inputs)
    except Exception as exc:
        raise PricingScenarioError("economic_inputs_invalid") from None
    cost_version = _text(cost_version, "cost_version_required")
    if not isinstance(evidence_refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
        raise PricingScenarioError("evidence_refs_invalid")
    if not evidence_refs:
        return {"status": "pending", "currency": base.currency, "cost_version": cost_version,
                "scenarios": [], "missing_data": ["evidence_refs"], "external_mutation": "not_executed"}
    if not isinstance(scenarios, list) or not scenarios:
        raise PricingScenarioError("scenarios_required")
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    missing: list[str] = []
    for raw in scenarios:
        if not isinstance(raw, Mapping):
            raise PricingScenarioError("scenario_invalid")
        scenario_id = _text(raw.get("id"), "scenario_id_required")
        if scenario_id in seen:
            raise PricingScenarioError("scenario_duplicate")
        seen.add(scenario_id)
        explicit_price = _decimal(raw.get("price"), "scenario_price_invalid", allow_none=True)
        discount = _decimal(raw.get("discount_pct"), "discount_pct_invalid", allow_none=True)
        ads_spend = _decimal(raw.get("ads_spend"), "ads_spend_invalid", allow_none=True)
        if explicit_price is None and discount is None:
            raise PricingScenarioError("scenario_price_or_discount_required")
        if discount is not None and discount > Decimal("100"):
            raise PricingScenarioError("discount_pct_invalid")
        if explicit_price is not None and discount is not None:
            raise PricingScenarioError("scenario_price_discount_conflict")
        price = explicit_price if explicit_price is not None else base.price * (Decimal("1") - discount / Decimal("100"))
        if price < 0:
            raise PricingScenarioError("scenario_price_invalid")
        scenario_inputs = base.model_copy(update={"price": price})
        economics = calculate_economics(scenario_inputs)
        contribution_after_ads = None
        contribution_pct_after_ads = None
        ads_status = "unknown"
        if ads_spend is not None:
            contribution_after_ads = Decimal(economics["unit_contribution"]) - ads_spend
            contribution_pct_after_ads = None if price == 0 else contribution_after_ads / price * Decimal("100")
            ads_status = "declared"
        else:
            missing.append(f"ads_spend:{scenario_id}")
        normalized.append({"id": scenario_id, "price": format(price, "f"),
                           "discount_pct": None if discount is None else format(discount, "f"),
                           "ads_spend": None if ads_spend is None else format(ads_spend, "f"),
                           "ads_status": ads_status, "currency": base.currency,
                           "total_reported_cost": economics["total_reported_cost"],
                           "unit_contribution": economics["unit_contribution"],
                           "contribution_after_ads": None if contribution_after_ads is None else format(contribution_after_ads, "f"),
                           "contribution_pct_after_ads": None if contribution_pct_after_ads is None else format(contribution_pct_after_ads, "f"),
                           "assumptions": ["declared_costs_only", "no_fx_or_inferred_tax"]})
    return {"status": "ready_for_review" if not missing else "pending", "currency": base.currency,
            "cost_version": cost_version, "evidence_refs": list(dict.fromkeys(evidence_refs)),
            "scenarios": normalized, "missing_data": list(dict.fromkeys(missing)),
            "authorization_required": True, "external_mutation": "not_executed"}


def propose_price_limit(scenarios: Mapping[str, Any], *, minimum_contribution: Any,
                        approver_ref: str | None = None) -> dict[str, Any]:
    """Prepare a reviewable limit from scenarios; approval is never inferred."""
    if not isinstance(scenarios, Mapping) or scenarios.get("status") != "ready_for_review":
        return {"status": "pending", "reason": "scenarios_incomplete", "limit": None,
                "external_mutation": "not_executed"}
    threshold = _decimal(minimum_contribution, "minimum_contribution_invalid")
    currency = scenarios.get("currency")
    raw_items = scenarios.get("scenarios")
    if not isinstance(currency, str) or not currency.strip() or not isinstance(raw_items, list) or not raw_items:
        return {"status": "pending", "reason": "scenarios_invalid", "limit": None,
                "external_mutation": "not_executed"}

    eligible: list[Mapping[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, Mapping):
            return {"status": "pending", "reason": "scenarios_invalid", "limit": None,
                    "external_mutation": "not_executed"}
        try:
            _text(item.get("id"), "scenario_id_required")
            price = _decimal(item.get("price"), "scenario_price_invalid")
            contribution = _signed_decimal(item.get("contribution_after_ads"), "contribution_invalid")
        except PricingScenarioError:
            return {"status": "pending", "reason": "scenarios_invalid", "limit": None,
                    "external_mutation": "not_executed"}
        if item.get("currency") != currency:
            return {"status": "pending", "reason": "scenarios_currency_mismatch", "limit": None,
                    "external_mutation": "not_executed"}
        if contribution >= threshold and price is not None:
            eligible.append(item)
    if not eligible:
        return {"status": "inconclusive", "reason": "no_scenario_meets_contribution", "limit": None,
                "external_mutation": "not_executed"}
    selected = min(eligible, key=lambda item: _decimal(item["price"], "scenario_price_invalid"))
    return {"status": "ready_for_review", "limit": {"price": selected["price"], "currency": currency,
                                                       "source_scenario": selected["id"], "minimum_contribution": format(threshold, "f")},
            "approver_ref": approver_ref, "approval_required": True, "external_mutation": "not_executed"}


__all__ = ["PricingScenarioError", "simulate_price_scenarios", "propose_price_limit"]
