"""End-to-end Amazon Custom flow checks (SPEC-31).

This module exercises a controlled fixture from buyer input to production
specification.  It does not create a buyer order, enroll a program, or send a
production instruction externally.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .custom_readiness import CustomReadinessError, validate_custom_selection, verify_custom_flow


class CustomFlowError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def assess_custom_flow(*, model: Mapping[str, Any], captured: Mapping[str, Any],
                       production: Mapping[str, Any], costs_validated: bool,
                       logistics_validated: bool, rule_version: str | None) -> dict[str, Any]:
    """Evaluate an assisted fixture and preserve every unresolved dependency."""
    if not isinstance(model, Mapping) or not isinstance(captured, Mapping) or not isinstance(production, Mapping):
        raise CustomFlowError("flow_inputs_required")
    options = model.get("inputs")
    if not isinstance(options, list):
        raise CustomFlowError("model_inputs_required")
    option_ids = {item.get("id") for item in options if isinstance(item, Mapping)}
    unknown = sorted(str(key) for key in captured if key not in option_ids)
    selection = validate_custom_selection(model, captured)
    missing: list[str] = []
    if unknown:
        missing.extend(f"unknown_selection:{key}" for key in unknown)
    for option in options:
        if not isinstance(option, Mapping):
            raise CustomFlowError("model_option_invalid")
        option_id = option.get("id")
        if option.get("additional_cost") is None or option.get("lead_time") is None:
            missing.append(f"cost_or_lead_time:{option_id}")
        if option.get("fabricable") is not True:
            missing.append(f"fabricability:{option_id}")
    if costs_validated is not True:
        missing.append("custom_costs")
    if logistics_validated is not True:
        missing.append("custom_logistics")
    if not isinstance(rule_version, str) or not rule_version.strip():
        missing.append("custom_rule_version")
    if not isinstance(model.get("production_handoff"), str) or not model["production_handoff"].strip():
        missing.append("production_handoff")
    if unknown or selection["status"] != "valid":
        return {"status": "invalid", "reason": "captured_selection_invalid", "selection": selection,
                "missing_data": list(dict.fromkeys(missing)), "production_spec": None,
                "external_mutation": "not_executed"}
    transmission = verify_custom_flow(captured, production, model=model)
    if transmission["status"] != "passed":
        return {"status": "invalid", "reason": "production_transmission_mismatch", "selection": selection,
                "transmission": transmission, "missing_data": list(dict.fromkeys(missing)),
                "production_spec": selection["production_spec"], "external_mutation": "not_executed"}
    missing = list(dict.fromkeys(missing))
    return {"status": "ready_for_review" if not missing else "pending",
            "selection": selection, "transmission": transmission,
            "production_spec": selection["production_spec"], "rule_version": rule_version,
            "missing_data": missing, "activation_requested": False,
            "external_mutation": "not_executed"}


__all__ = ["CustomFlowError", "assess_custom_flow"]
