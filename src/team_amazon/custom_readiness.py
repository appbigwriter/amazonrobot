"""Read-only Amazon Custom/personalization readiness contracts (SPEC-31)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class CustomReadinessError(ValueError):
    """Stable local contract error; no enrollment or deployment occurs."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


ELIGIBILITY = {"confirmed", "pending", "not_eligible", "unknown"}
REGIONAL = {"available", "unavailable", "unknown"}
SUITABILITY = {"suitable", "conditional", "unsuitable", "unknown"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CustomReadinessError(code)
    return value.strip()


def _refs(value: Any, code: str = "evidence_refs_invalid") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise CustomReadinessError(code)
    return list(dict.fromkeys(ref for ref in value if isinstance(ref, str) and ref.strip()))


def assess_custom(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Assess need, local availability, account eligibility and suitability independently."""
    if not isinstance(facts, Mapping):
        raise CustomReadinessError("facts_must_be_object")
    product_id = _text(facts.get("product_id"), "product_id_required")
    account_id = _text(facts.get("account_id"), "account_id_required")
    marketplace_id = _text(facts.get("marketplace_id"), "marketplace_id_required")
    need = facts.get("personalization_need")
    if not isinstance(need, bool):
        raise CustomReadinessError("personalization_need_required")
    regional = facts.get("regional_availability", "unknown")
    suitability = facts.get("product_suitability", "unknown")
    if regional not in REGIONAL:
        raise CustomReadinessError("regional_availability_invalid")
    if suitability not in SUITABILITY:
        raise CustomReadinessError("product_suitability_invalid")
    eligibility = facts.get("eligibility")
    if not isinstance(eligibility, Mapping):
        raise CustomReadinessError("eligibility_required")
    eligibility_status = eligibility.get("status", "unknown")
    if eligibility_status not in ELIGIBILITY:
        raise CustomReadinessError("eligibility_status_invalid")
    refs = _refs(eligibility.get("evidence_refs"))
    rules = _refs(eligibility.get("rule_refs"), "rule_refs_invalid")
    missing: list[str] = []
    if eligibility_status == "confirmed" and not refs:
        missing.append("eligibility_evidence")
    if eligibility_status == "confirmed" and not rules:
        missing.append("eligibility_rules")
    for field in ("checked_at", "valid_until"):
        if not isinstance(eligibility.get(field), str) or not eligibility[field].strip():
            missing.append(f"eligibility_{field}")
    if not need:
        status = "not_recommended"
        reason = "personalization_not_needed"
    elif regional == "unavailable":
        status = "not_recommended"
        reason = "regional_program_unavailable"
    elif eligibility_status == "not_eligible":
        status = "not_recommended"
        reason = "account_not_eligible"
    elif suitability == "unsuitable":
        status = "not_recommended"
        reason = "product_unsuitable"
    elif regional == "unknown" or eligibility_status in {"unknown", "pending"} or suitability == "unknown" or missing:
        status = "pending"
        reason = "local_conditions_not_confirmed"
    else:
        status = "eligible_for_review"
        reason = "conditions_supplied_for_review"
    return {
        "status": status,
        "product_id": product_id,
        "account_id": account_id,
        "marketplace_id": marketplace_id,
        "regional_availability": regional,
        "product_suitability": suitability,
        "eligibility": {"status": eligibility_status, "checked_at": eligibility.get("checked_at"),
                         "valid_until": eligibility.get("valid_until"), "evidence_refs": refs, "rule_refs": rules},
        "reason": reason,
        "missing_data": missing,
        "alternatives": list(facts.get("alternatives", [])) if isinstance(facts.get("alternatives", []), list) else [],
        "enrollment_requested": False,
        "external_mutation": "not_executed",
    }


def build_custom_model(options: list[Mapping[str, Any]], *, pricing_rules: list[Mapping[str, Any]] | None = None,
                       production_handoff: str | None = None) -> dict[str, Any]:
    """Build a constrained input model; values remain reviewable, not deployed."""
    if not isinstance(options, list) or not options:
        raise CustomReadinessError("custom_options_required")
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    missing: list[str] = []
    for raw in options:
        if not isinstance(raw, Mapping):
            raise CustomReadinessError("custom_option_invalid")
        option_id = _text(raw.get("id"), "custom_option_id_required")
        if option_id in seen:
            raise CustomReadinessError("custom_option_duplicate")
        seen.add(option_id)
        kind = _text(raw.get("kind"), "custom_option_kind_required")
        label = _text(raw.get("label"), "custom_option_label_required")
        required = raw.get("required", False)
        if not isinstance(required, bool):
            raise CustomReadinessError("custom_option_required_invalid")
        constraints = raw.get("constraints", {})
        if not isinstance(constraints, Mapping):
            raise CustomReadinessError("custom_constraints_invalid")
        fabricable = raw.get("fabricable", "unknown")
        if fabricable not in {True, False, "unknown"}:
            raise CustomReadinessError("custom_fabricability_invalid")
        cost = raw.get("additional_cost")
        lead_time = raw.get("lead_time")
        if cost is None or lead_time is None:
            missing.append(f"cost_or_lead_time:{option_id}")
        if fabricable is not True:
            missing.append(f"fabricability:{option_id}")
        normalized.append({"id": option_id, "kind": kind, "label": label, "required": required,
                           "constraints": dict(constraints), "fabricable": fabricable,
                           "additional_cost": cost, "lead_time": lead_time})
    if pricing_rules is not None and (not isinstance(pricing_rules, list) or any(not isinstance(item, Mapping) for item in pricing_rules)):
        raise CustomReadinessError("pricing_rules_invalid")
    return {"status": "ready_for_review" if not missing else "pending", "inputs": normalized,
            "pricing_rules": [dict(item) for item in (pricing_rules or [])],
            "production_handoff": production_handoff if isinstance(production_handoff, str) else None,
            "missing_data": list(dict.fromkeys(missing)), "external_mutation": "not_executed"}


def validate_custom_selection(model: Mapping[str, Any], selection: Mapping[str, Any]) -> dict[str, Any]:
    """Check one controlled selection against the supplied model constraints."""
    if not isinstance(model, Mapping) or not isinstance(selection, Mapping):
        raise CustomReadinessError("selection_contract_required")
    options = model.get("inputs")
    if not isinstance(options, list):
        raise CustomReadinessError("model_inputs_required")
    errors: list[str] = []
    normalized: dict[str, Any] = {}
    for option in options:
        option_id = option.get("id") if isinstance(option, Mapping) else None
        if not isinstance(option_id, str):
            raise CustomReadinessError("model_option_invalid")
        if option.get("required") and option_id not in selection:
            errors.append(f"missing:{option_id}")
            continue
        if option_id not in selection:
            continue
        if option.get("fabricable") is not True:
            errors.append(f"not_fabricable:{option_id}")
            continue
        value = selection[option_id]
        constraints = option.get("constraints", {})
        if option.get("kind") == "text" and not isinstance(value, str):
            errors.append(f"text_required:{option_id}")
            continue
        if isinstance(constraints, Mapping) and isinstance(constraints.get("max_length"), int) and isinstance(value, str) and len(value) > constraints["max_length"]:
            errors.append(f"max_length:{option_id}")
            continue
        allowed = constraints.get("allowed_values") if isinstance(constraints, Mapping) else None
        if isinstance(allowed, list) and value not in allowed:
            errors.append(f"allowed_values:{option_id}")
            continue
        normalized[option_id] = value
    return {"status": "valid" if not errors else "invalid", "selection": normalized,
            "errors": errors, "production_spec": normalized, "external_mutation": "not_executed"}


def verify_custom_flow(captured: Mapping[str, Any], production: Mapping[str, Any], *, model: Mapping[str, Any]) -> dict[str, Any]:
    """Require production to receive an equivalent validated specification."""
    captured_check = validate_custom_selection(model, captured)
    if captured_check["status"] != "valid":
        return {"status": "failed", "reason": "captured_selection_invalid", "captured": captured_check,
                "production": production, "external_mutation": "not_executed"}
    if not isinstance(production, Mapping):
        raise CustomReadinessError("production_spec_required")
    lost = [key for key, value in captured_check["production_spec"].items() if production.get(key) != value]
    return {"status": "passed" if not lost else "failed", "lost_fields": lost,
            "captured": captured_check["production_spec"], "production": dict(production),
            "external_mutation": "not_executed"}


__all__ = ["CustomReadinessError", "assess_custom", "build_custom_model", "validate_custom_selection", "verify_custom_flow"]
