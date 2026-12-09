"""Review-only limited campaign test preparation (SPEC-16 US-16-02)."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any


class LimitedTestError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LimitedTestError(code)
    return value.strip()


def _number(value: Any, code: str) -> Decimal:
    if isinstance(value, bool):
        raise LimitedTestError(code)
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise LimitedTestError(code) from None
    if not result.is_finite() or result <= 0:
        raise LimitedTestError(code)
    return result


def prepare_limited_test(*, test_id: str, account_id: str, marketplace_id: str, product_id: str,
                         product_readiness: Mapping[str, Any], economic_model: Mapping[str, Any],
                         inventory: Mapping[str, Any], objective: str, targeting: list[Mapping[str, Any]],
                         budget: Mapping[str, Any], duration: str, stop_rules: list[str]) -> dict[str, Any]:
    """Prepare a bounded campaign proposal; never reserves or spends budget."""
    test_id = _text(test_id, "test_id_required")
    account_id = _text(account_id, "account_id_required")
    marketplace_id = _text(marketplace_id, "marketplace_id_required")
    product_id = _text(product_id, "product_id_required")
    objective = _text(objective, "objective_required")
    duration = _text(duration, "duration_required")
    if not isinstance(product_readiness, Mapping) or not isinstance(economic_model, Mapping) or not isinstance(inventory, Mapping):
        raise LimitedTestError("readiness_models_required")
    if not isinstance(targeting, list) or not targeting or any(not isinstance(item, Mapping) for item in targeting):
        raise LimitedTestError("targeting_required")
    if not isinstance(stop_rules, list) or not stop_rules or any(not isinstance(item, str) or not item.strip() for item in stop_rules):
        raise LimitedTestError("stop_rules_required")
    if not isinstance(budget, Mapping):
        raise LimitedTestError("budget_required")
    amount = _number(budget.get("amount"), "budget_amount_invalid")
    currency = _text(budget.get("currency"), "budget_currency_required")
    period = _text(budget.get("period"), "budget_period_required")
    policy_ref = _text(budget.get("policy_ref"), "budget_policy_required")
    missing: list[str] = []
    blockers: list[str] = []
    product_status = product_readiness.get("status")
    if product_status not in {"ready", "pass", "ready_for_review"}:
        missing.append("product_readiness")
    if not isinstance(product_readiness.get("evidence_refs"), list) or not product_readiness.get("evidence_refs"):
        missing.append("product_evidence")
    if economic_model.get("status") not in {"calculated", "ready", "ready_for_review"}:
        missing.append("economic_model")
    if not isinstance(economic_model.get("cost_version"), str) or not economic_model.get("cost_version").strip():
        missing.append("economic_version")
    if not isinstance(economic_model.get("evidence_refs"), list) or not economic_model.get("evidence_refs"):
        missing.append("economic_evidence")
    stock_status = inventory.get("status", "unknown")
    if stock_status == "unknown":
        missing.append("inventory_confirmation")
    elif stock_status == "zero":
        blockers.append("stock_zero")
    elif stock_status != "observed":
        raise LimitedTestError("inventory_status_invalid")
    else:
        units = inventory.get("units")
        if units is None:
            missing.append("inventory_units")
        elif isinstance(units, bool) or not isinstance(units, (int, Decimal, float)) or Decimal(str(units)) <= 0:
            blockers.append("stock_insufficient")
    status = "not_recommended" if blockers else "eligible_for_review" if not missing else "pending"
    return {"status": status, "test_id": test_id, "account_id": account_id, "marketplace_id": marketplace_id,
            "product_id": product_id, "objective": objective, "targeting": [dict(item) for item in targeting],
            "budget": {"amount": str(amount), "currency": currency, "period": period, "policy_ref": policy_ref},
            "duration": duration, "stop_rules": list(dict.fromkeys(item.strip() for item in stop_rules)),
            "missing_data": list(dict.fromkeys(missing)), "blockers": list(dict.fromkeys(blockers)),
            "authorization_required": True, "execution_status": "not_started", "external_mutation": "not_executed"}


__all__ = ["LimitedTestError", "prepare_limited_test"]
