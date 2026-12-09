"""Review-only Ads readiness, planning and evaluation contracts (SPEC-34)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from collections.abc import Mapping
from typing import Any


class AdsReadinessError(ValueError):
    """Stable local contract error; no Ads mutation is performed."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


GATES = ("catalog", "offer", "eligibility", "capacity", "finance")


def _decimal(value: Any, code: str) -> Decimal:
    if isinstance(value, bool):
        raise AdsReadinessError(code)
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise AdsReadinessError(code) from None
    if not number.is_finite() or number < 0:
        raise AdsReadinessError(code)
    return number


def _count(value: Any, code: str) -> Decimal:
    number = _decimal(value, code)
    if number != number.to_integral_value():
        raise AdsReadinessError(code)
    return number


def _refs(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple, set)):
        return []
    return list(dict.fromkeys(ref for ref in value if isinstance(ref, str) and ref.strip()))


def _instant(value: Any, code: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AdsReadinessError(code)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise AdsReadinessError(code) from None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _reference_now(value: Any) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if not isinstance(value, datetime):
        raise AdsReadinessError("now_invalid")
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def assess_readiness(readiness: Mapping[str, Any], *, now: datetime | None = None) -> dict[str, Any]:
    """Require every gate to be passing, evidenced and still valid."""
    if not isinstance(readiness, Mapping):
        raise AdsReadinessError("readiness_must_be_object")
    now = _reference_now(now)
    gates: dict[str, dict[str, Any]] = {}
    blockers: list[str] = []
    missing: list[str] = []
    for name in GATES:
        raw = readiness.get(name)
        if not isinstance(raw, Mapping):
            gates[name] = {"status": "pending", "evidence_refs": []}
            missing.append(f"gate:{name}")
            continue
        status = raw.get("status")
        refs = _refs(raw.get("evidence_refs"))
        if status not in {"pass", "pending", "fail"}:
            raise AdsReadinessError("gate_status_invalid")
        gate = {"status": status, "evidence_refs": refs, "checked_at": raw.get("checked_at"),
                "valid_until": raw.get("valid_until"), "source_version": raw.get("source_version")}
        if not refs:
            missing.append(f"gate_evidence:{name}")
        if status == "fail":
            blockers.append(f"gate_failed:{name}")
        elif status != "pass":
            missing.append(f"gate_pending:{name}")
        for field in ("checked_at", "valid_until", "source_version"):
            if not isinstance(gate[field], str) or not gate[field].strip():
                missing.append(f"gate_{field}:{name}")
        if isinstance(gate["valid_until"], str) and gate["valid_until"].strip():
            expires = _instant(gate["valid_until"], "gate_valid_until_invalid")
            if expires <= now:
                missing.append(f"gate_stale:{name}")
                gate["status"] = "pending"
        gates[name] = gate
    status = "not_recommended" if blockers else ("eligible_for_review" if not missing else "pending")
    return {"status": status, "gates": gates, "blockers": list(dict.fromkeys(blockers)),
            "missing_data": list(dict.fromkeys(missing)), "external_mutation": "not_executed"}


def prepare_campaign_plan(*, readiness: Mapping[str, Any], account_id: str, marketplace_id: str,
                          product_ids: list[str], objective: str, targeting: list[Mapping[str, Any]],
                          budget: Mapping[str, Any], evaluation: Mapping[str, Any],
                          aggregate_limit: Any | None = None, existing_reserved: Any = 0,
                          exposure_snapshot: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Prepare a bounded plan; caller still needs human authorization/executor."""
    gate_result = assess_readiness(readiness)
    missing = list(gate_result["missing_data"])
    blockers = list(gate_result["blockers"])
    if not isinstance(account_id, str) or not account_id.strip() or not isinstance(marketplace_id, str) or not marketplace_id.strip():
        raise AdsReadinessError("campaign_context_required")
    if not isinstance(product_ids, list) or not product_ids or any(not isinstance(item, str) or not item.strip() for item in product_ids):
        raise AdsReadinessError("campaign_products_required")
    if not isinstance(objective, str) or not objective.strip():
        raise AdsReadinessError("campaign_objective_required")
    if not isinstance(targeting, list) or not targeting or any(not isinstance(item, Mapping) for item in targeting):
        raise AdsReadinessError("campaign_targeting_required")
    if not isinstance(budget, Mapping):
        raise AdsReadinessError("campaign_budget_required")
    amount = _decimal(budget.get("amount"), "campaign_budget_amount_invalid")
    currency = budget.get("currency")
    period = budget.get("period")
    policy_ref = budget.get("policy_ref")
    if amount <= 0:
        raise AdsReadinessError("campaign_budget_positive_required")
    if not isinstance(currency, str) or not currency.strip() or not isinstance(period, str) or not period.strip() or not isinstance(policy_ref, str) or not policy_ref.strip():
        raise AdsReadinessError("campaign_budget_contract_incomplete")
    if not isinstance(evaluation, Mapping):
        raise AdsReadinessError("campaign_evaluation_required")
    for field in ("window", "attribution"):
        if not isinstance(evaluation.get(field), str) or not evaluation[field].strip():
            raise AdsReadinessError(f"campaign_{field}_required")
    if not isinstance(evaluation.get("stop_rules"), list) or not evaluation["stop_rules"]:
        raise AdsReadinessError("campaign_stop_rules_required")
    reserved = _decimal(existing_reserved, "campaign_reserved_invalid")
    if aggregate_limit is not None:
        limit = _decimal(aggregate_limit, "campaign_limit_invalid")
        if reserved + amount > limit:
            blockers.append("aggregate_budget_exceeded")
    exposure_gate = None
    if exposure_snapshot is not None:
        exposure_gate = assess_exposure_gate(exposure_snapshot, amount=amount, currency=currency)
        blockers.extend(exposure_gate["blockers"])
        missing.extend(exposure_gate["missing_data"])
    status = "eligible_for_review" if gate_result["status"] == "eligible_for_review" and not blockers else (
        "not_recommended" if blockers else "pending")
    return {"status": status, "account_id": account_id, "marketplace_id": marketplace_id,
            "product_ids": list(dict.fromkeys(product_ids)), "objective": objective,
            "targeting": [dict(item) for item in targeting],
            "budget": {"amount": str(amount), "currency": currency, "period": period, "policy_ref": policy_ref},
            "evaluation": {"window": evaluation["window"], "attribution": evaluation["attribution"],
                           "stop_rules": list(evaluation["stop_rules"])},
            "readiness": gate_result, "blockers": list(dict.fromkeys(blockers)),
            "missing_data": list(dict.fromkeys(missing)), "exposure_gate": exposure_gate,
            "authorization_required": True,
            "external_mutation": "not_executed"}


def assess_exposure_gate(snapshot: Mapping[str, Any], *, amount: Decimal | int | str,
                         currency: str) -> dict[str, Any]:
    """Use a previously observed envelope as a campaign gate, never as permission."""
    if not isinstance(snapshot, Mapping):
        raise AdsReadinessError("exposure_snapshot_required")
    amount_value = _decimal(amount, "campaign_budget_amount_invalid")
    if amount_value <= 0:
        raise AdsReadinessError("campaign_budget_positive_required")
    if not isinstance(currency, str) or not currency.strip():
        raise AdsReadinessError("campaign_budget_currency_required")
    blockers: list[str] = []
    missing: list[str] = []
    snapshot_currency = snapshot.get("currency")
    if snapshot_currency != currency.upper():
        blockers.append("exposure_currency_mismatch")
    status = snapshot.get("status")
    available = snapshot.get("available_exposure")
    if status in {"exposure_unknown", "unknown"} or available is None:
        missing.append("exposure_unknown")
    elif status == "stale":
        missing.append("exposure_stale")
    else:
        available_value = _decimal(available, "exposure_available_invalid")
        if available_value < amount_value:
            blockers.append("exposure_insufficient")
    if snapshot.get("guaranteed") is not True:
        missing.append("exposure_not_guaranteed")
    return {"status": "not_recommended" if blockers else "pending" if missing else "pass",
            "requested_amount": str(amount_value), "currency": currency.upper(),
            "available_exposure": None if available is None else str(_decimal(available, "exposure_available_invalid")),
            "blockers": list(dict.fromkeys(blockers)), "missing_data": list(dict.fromkeys(missing)),
            "external_mutation": "not_executed"}


def evaluate_delivery(metrics: Mapping[str, Any], *, acos_target_pct: Any | None = None,
                      minimum_clicks: int = 10) -> dict[str, Any]:
    """Evaluate observed delivery without claiming causal or mature success."""
    if not isinstance(metrics, Mapping):
        raise AdsReadinessError("delivery_metrics_required")
    if isinstance(minimum_clicks, bool) or not isinstance(minimum_clicks, int) or minimum_clicks < 0:
        raise AdsReadinessError("minimum_clicks_invalid")
    missing = []
    for field in ("spend", "sales", "clicks", "impressions"):
        if field not in metrics or metrics[field] is None:
            missing.append(field)
    if metrics.get("attribution") not in {"confirmed", "mature"}:
        missing.append("attribution_maturity")
    if metrics.get("window_mature") is not True:
        missing.append("evaluation_window")
    spend = _decimal(metrics.get("spend", 0), "delivery_metric_invalid")
    sales = _decimal(metrics.get("sales", 0), "delivery_metric_invalid")
    clicks = _count(metrics.get("clicks", 0), "delivery_metric_invalid")
    impressions = _count(metrics.get("impressions", 0), "delivery_metric_invalid")
    if clicks < Decimal(str(minimum_clicks)):
        missing.append("minimum_clicks")
    acos = None if sales == 0 else spend / sales * Decimal("100")
    decision = "inconclusive"
    if not missing and acos is not None:
        if acos_target_pct is not None and acos <= _decimal(acos_target_pct, "acos_target_invalid"):
            decision = "maintain"
        elif acos_target_pct is not None:
            decision = "adjust_or_stop_review"
        else:
            decision = "review"
    return {"status": "inconclusive" if missing else "evaluated", "decision": decision,
            "spend": str(spend), "sales": str(sales), "clicks": str(clicks), "impressions": str(impressions),
            "acos_pct": None if acos is None else str(acos), "missing_data": list(dict.fromkeys(missing)),
            "causal_claim": False, "external_mutation": "not_executed"}


__all__ = ["AdsReadinessError", "assess_readiness", "assess_exposure_gate", "evaluate_delivery", "prepare_campaign_plan"]
