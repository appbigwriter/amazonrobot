"""Versioned experiment decision records (SPEC-16/36 US-16-04)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class ExperimentDecisionError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ExperimentDecisionError(code)
    return value.strip()


def record_experiment_decision(*, experiment: Mapping[str, Any], evaluation: Mapping[str, Any],
                               decision_id: str, reviewer_id: str, decision: str,
                               rationale: str) -> dict[str, Any]:
    """Bind a human-reviewable decision to one evaluated experiment revision."""
    if not isinstance(experiment, Mapping) or not isinstance(evaluation, Mapping):
        raise ExperimentDecisionError("decision_inputs_required")
    decision_id = _text(decision_id, "decision_id_required")
    reviewer_id = _text(reviewer_id, "reviewer_id_required")
    rationale = _text(rationale, "rationale_required")
    if decision not in {"maintain", "revise", "stop", "collect_more_data"}:
        raise ExperimentDecisionError("decision_invalid")
    if evaluation.get("experiment_id") != experiment.get("experiment_id"):
        raise ExperimentDecisionError("experiment_identity_mismatch")
    if evaluation.get("version") != experiment.get("version"):
        raise ExperimentDecisionError("experiment_version_stale")
    if not isinstance(evaluation.get("decision_rules"), list) or not evaluation.get("decision_rules"):
        raise ExperimentDecisionError("decision_rules_required")
    evidence_refs = evaluation.get("evidence_refs")
    if not isinstance(evidence_refs, list) or not evidence_refs:
        raise ExperimentDecisionError("decision_evidence_required")
    result = evaluation.get("result")
    if result not in {"favorable", "unfavorable", "inconclusive"}:
        raise ExperimentDecisionError("evaluation_result_invalid")
    if result == "inconclusive" and decision in {"maintain", "stop"}:
        raise ExperimentDecisionError("inconclusive_decision_requires_review")
    if result == "favorable" and decision == "stop":
        reason = "stop_after_favorable_requires_explicit_risk_rationale"
    else:
        reason = None
    return {"decision_id": decision_id, "experiment_id": experiment.get("experiment_id"),
            "version": experiment.get("version"), "result": result, "decision": decision,
            "rationale": rationale, "reviewer_id": reviewer_id,
            "evidence_refs": list(dict.fromkeys(evidence_refs)),
            "decision_rules": [dict(rule) for rule in evaluation["decision_rules"]],
            "sample_count": evaluation.get("sample_count"), "causal_claim": evaluation.get("causal_claim") is True,
            "status": "closed" if result != "inconclusive" else "evaluating",
            "next_action": "collect_more_data_or_review" if result == "inconclusive" else decision,
            "review_warnings": [reason] if reason else [], "external_mutation": "not_executed"}


__all__ = ["ExperimentDecisionError", "record_experiment_decision"]
