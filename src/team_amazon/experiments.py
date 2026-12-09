"""Versioned, review-only experiment contracts (SPEC-36)."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any


class ExperimentError(ValueError):
    """Stable local contract error; no experiment or external action starts."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


DESIGNS = {"observational", "controlled", "native_if_available"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ExperimentError(code)
    return value.strip()


def _refs(value: Any, code: str = "evidence_refs_invalid") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise ExperimentError(code)
    items = sorted(value, key=str) if isinstance(value, set) else value
    refs: list[str] = []
    for ref in items:
        if not isinstance(ref, str) or not ref.strip():
            raise ExperimentError(code)
        clean = ref.strip()
        if clean not in refs:
            refs.append(clean)
    return refs


def _decimal(value: Any, code: str) -> Decimal:
    if isinstance(value, bool):
        raise ExperimentError(code)
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ExperimentError(code) from None
    if not result.is_finite() or result < 0:
        raise ExperimentError(code)
    return result


def _instant(value: Any, code: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ExperimentError(code)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ExperimentError(code) from None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def draft_experiment(*, experiment_id: str, hypothesis: str, design: str, population: list[str],
                     intervention_proposal_ref: str | None, primary_metric: str, guardrails: list[Mapping[str, Any]],
                     baseline_ref: str, decision_rules: list[Mapping[str, Any]], budget_policy_ref: str | None,
                     version: str = "v1", evidence_refs: list[str] | None = None) -> dict[str, Any]:
    """Create a versioned draft/ready plan without enabling an intervention."""
    experiment_id = _text(experiment_id, "experiment_id_required")
    hypothesis = _text(hypothesis, "hypothesis_required")
    primary_metric = _text(primary_metric, "primary_metric_required")
    baseline_ref = _text(baseline_ref, "baseline_ref_required")
    version = _text(version, "experiment_version_required")
    if not isinstance(design, str) or not design.strip() or design.strip() not in DESIGNS:
        raise ExperimentError("experiment_design_invalid")
    if not isinstance(population, list) or not population or any(not isinstance(item, str) or not item.strip() for item in population):
        raise ExperimentError("experiment_population_required")
    population = list(dict.fromkeys(item.strip() for item in population))
    if not isinstance(guardrails, list) or not guardrails or any(not isinstance(item, Mapping) for item in guardrails):
        raise ExperimentError("experiment_guardrails_required")
    if not isinstance(decision_rules, list) or not decision_rules or any(not isinstance(item, Mapping) for item in decision_rules):
        raise ExperimentError("experiment_decision_rules_required")
    missing: list[str] = []
    if intervention_proposal_ref is not None and (not isinstance(intervention_proposal_ref, str) or not intervention_proposal_ref.strip()):
        raise ExperimentError("intervention_proposal_ref_invalid")
    if budget_policy_ref is not None and (not isinstance(budget_policy_ref, str) or not budget_policy_ref.strip()):
        raise ExperimentError("budget_policy_ref_invalid")
    intervention_proposal_ref = intervention_proposal_ref.strip() if isinstance(intervention_proposal_ref, str) else None
    budget_policy_ref = budget_policy_ref.strip() if isinstance(budget_policy_ref, str) else None
    if not intervention_proposal_ref:
        missing.append("intervention_proposal_ref")
    if not budget_policy_ref:
        missing.append("budget_policy_ref")
    refs = _refs(evidence_refs)
    if not refs:
        missing.append("evidence_refs")
    status = "ready" if not missing else "draft"
    return {"experiment_id": experiment_id, "version": version, "hypothesis": hypothesis, "design": design.strip(),
            "population": population, "intervention_proposal_ref": intervention_proposal_ref,
            "primary_metric": primary_metric, "guardrails": deepcopy(guardrails),
            "baseline_ref": baseline_ref, "decision_rules": deepcopy(decision_rules),
            "budget_policy_ref": budget_policy_ref, "evidence_refs": refs, "status": status,
            "missing_data": missing, "result": None, "external_mutation": "not_executed"}


def authorize_start(experiment: Mapping[str, Any], proposal: Mapping[str, Any]) -> dict[str, Any]:
    """Check a proposal/version binding; executor remains a separate capability."""
    if not isinstance(experiment, Mapping) or not isinstance(proposal, Mapping):
        raise ExperimentError("experiment_proposal_required")
    blockers: list[str] = []
    if experiment.get("status") != "ready":
        blockers.append("experiment_not_ready")
    proposal_id = proposal.get("id").strip() if isinstance(proposal.get("id"), str) else proposal.get("id")
    expected_proposal_id = (experiment.get("intervention_proposal_ref").strip()
                            if isinstance(experiment.get("intervention_proposal_ref"), str)
                            else experiment.get("intervention_proposal_ref"))
    proposal_version = proposal.get("version").strip() if isinstance(proposal.get("version"), str) else proposal.get("version")
    experiment_version = experiment.get("version").strip() if isinstance(experiment.get("version"), str) else experiment.get("version")
    if not isinstance(expected_proposal_id, str) or not expected_proposal_id:
        blockers.append("intervention_proposal_ref_missing")
    elif proposal_id != expected_proposal_id:
        blockers.append("intervention_proposal_mismatch")
    if not isinstance(experiment_version, str) or not experiment_version:
        blockers.append("experiment_version_missing")
    elif proposal_version != experiment_version:
        blockers.append("experiment_version_stale")
    if proposal.get("approved") is not True:
        blockers.append("approval_required")
    return {"status": "ready_to_execute" if not blockers else "blocked", "experiment_id": experiment.get("experiment_id"),
            "version": experiment_version, "blockers": blockers, "authorization_required": True,
            "external_mutation": "not_executed"}


def monitor_guardrails(state: Mapping[str, Any], *, now: datetime | None = None) -> dict[str, Any]:
    """Apply conservative pause when cost/capacity data reaches or loses validity."""
    if not isinstance(state, Mapping):
        raise ExperimentError("guardrail_state_required")
    if now is None:
        now = datetime.now(timezone.utc)
    elif not isinstance(now, datetime):
        raise ExperimentError("now_invalid")
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    else:
        now = now.astimezone(timezone.utc)
    spent = _decimal(state.get("spent", 0), "spent_invalid")
    max_cost = _decimal(state.get("max_cost"), "max_cost_required")
    reasons: list[str] = []
    if spent >= max_cost:
        reasons.append("cost_limit_reached")
    if state.get("capacity_ok") is not True:
        reasons.append("capacity_protection_unavailable")
    observed_at = _instant(state.get("observed_at"), "guardrail_observed_at_required")
    max_age = state.get("max_age_seconds", 3600)
    if isinstance(max_age, bool) or not isinstance(max_age, int) or max_age < 0:
        raise ExperimentError("max_age_invalid")
    if now - observed_at > timedelta(seconds=max_age):
        reasons.append("protection_data_stale")
    if observed_at > now:
        reasons.append("protection_data_future")
    return {"status": "paused" if reasons else "running", "reasons": list(dict.fromkeys(reasons)),
            "spent": str(spent), "max_cost": str(max_cost), "external_mutation": "not_executed"}


def evaluate_experiment(experiment: Mapping[str, Any], *, sample_count: int, evidence_refs: list[str],
                        observed_effect: str | None, deviation: bool = False) -> dict[str, Any]:
    """Evaluate with original decision rules; underpowered/deviant data is inconclusive."""
    if not isinstance(experiment, Mapping):
        raise ExperimentError("experiment_required")
    experiment_id = _text(experiment.get("experiment_id"), "experiment_id_required")
    version = _text(experiment.get("version"), "experiment_version_required")
    design = experiment.get("design")
    if not isinstance(design, str) or design.strip() not in DESIGNS:
        raise ExperimentError("experiment_design_invalid")
    design = design.strip()
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 0:
        raise ExperimentError("sample_count_invalid")
    refs = _refs(experiment.get("evidence_refs"), "evidence_refs_invalid")
    for ref in _refs(evidence_refs):
        if ref not in refs:
            refs.append(ref)
    rules = experiment.get("decision_rules")
    if not isinstance(rules, list) or not rules:
        raise ExperimentError("decision_rules_required")
    min_samples = experiment.get("minimum_samples", 1)
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 1:
        raise ExperimentError("minimum_samples_invalid")
    missing: list[str] = []
    if not refs:
        missing.append("evidence_refs")
    if sample_count < min_samples:
        missing.append("sample_size")
    if deviation:
        missing.append("design_deviation")
    if observed_effect is not None:
        if not isinstance(observed_effect, str):
            raise ExperimentError("observed_effect_invalid")
        observed_effect = observed_effect.strip()
        if observed_effect not in {"positive", "negative", "neutral"}:
            raise ExperimentError("observed_effect_invalid")
    if missing or observed_effect is None:
        result = "inconclusive"
        decision = "collect_more_data_or_review"
    elif observed_effect == "positive":
        result = "favorable"
        decision = "maintain_or_iterate"
    else:
        result = "unfavorable"
        decision = "stop_or_revise"
    causal_claim = design == "controlled" and not deviation and not missing
    return {"status": "evaluated", "result": result, "decision": decision,
            "experiment_id": experiment_id, "version": version,
            "evidence_refs": refs, "sample_count": sample_count, "decision_rules": deepcopy(rules),
            "missing_data": missing, "causal_claim": causal_claim, "external_mutation": "not_executed"}


__all__ = ["ExperimentError", "authorize_start", "draft_experiment", "evaluate_experiment", "monitor_guardrails"]
