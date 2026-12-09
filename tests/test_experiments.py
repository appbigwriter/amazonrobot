from datetime import datetime, timezone

import pytest

from team_amazon.experiments import ExperimentError, authorize_start, draft_experiment, evaluate_experiment, monitor_guardrails


def experiment(**overrides):
    value = {
        "experiment_id": "exp-1", "hypothesis": "Melhorar título aumenta conversão", "design": "controlled",
        "population": ["p-1"], "intervention_proposal_ref": "prop-1", "primary_metric": "conversion_rate",
        "guardrails": [{"name": "max_cost", "value": "50"}], "baseline_ref": "baseline-1",
        "decision_rules": [{"if": "positive", "then": "maintain"}], "budget_policy_ref": "policy-1",
        "version": "v1", "evidence_refs": ["ev-design"],
    }
    value.update(overrides)
    return value


def test_complete_design_is_ready_but_does_not_execute():
    result = draft_experiment(**experiment())
    assert result["status"] == "ready"
    assert result["external_mutation"] == "not_executed"


def test_missing_metric_support_or_policy_remains_draft():
    result = draft_experiment(**experiment(evidence_refs=[], budget_policy_ref=None))
    assert result["status"] == "draft"
    assert "evidence_refs" in result["missing_data"]
    assert "budget_policy_ref" in result["missing_data"]


def test_start_requires_matching_approved_proposal_and_version():
    plan = draft_experiment(**experiment())
    ready = authorize_start(plan, {"id": "prop-1", "version": "v1", "approved": True})
    assert ready["status"] == "ready_to_execute"
    blocked = authorize_start(plan, {"id": "prop-1", "version": "v2", "approved": True})
    assert "experiment_version_stale" in blocked["blockers"]
    assert blocked["external_mutation"] == "not_executed"
    normalized = authorize_start(plan, {"id": " prop-1 ", "version": " v1 ", "approved": True})
    assert normalized["status"] == "ready_to_execute"
    malformed = authorize_start({"status": "ready"}, {"approved": True})
    assert malformed["status"] == "blocked"
    assert "intervention_proposal_ref_missing" in malformed["blockers"]
    assert "experiment_version_missing" in malformed["blockers"]


def test_guardrail_pauses_on_cost_capacity_or_stale_protection():
    now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
    paused = monitor_guardrails({"spent": "50", "max_cost": "50", "capacity_ok": True, "observed_at": "2026-12-09T11:59:00Z", "max_age_seconds": 3600}, now=now)
    assert paused["status"] == "paused"
    assert "cost_limit_reached" in paused["reasons"]
    stale = monitor_guardrails({"spent": "1", "max_cost": "50", "capacity_ok": True, "observed_at": "2026-12-09T10:00:00Z", "max_age_seconds": 60}, now=now)
    assert "protection_data_stale" in stale["reasons"]
    naive = monitor_guardrails({"spent": "1", "max_cost": "50", "capacity_ok": True, "observed_at": "2026-12-09T11:59:00Z", "max_age_seconds": 3600}, now=datetime(2026, 12, 9, 12))
    assert naive["status"] == "running"
    with pytest.raises(ExperimentError, match="now_invalid"):
        monitor_guardrails({"spent": "1", "max_cost": "50", "capacity_ok": True, "observed_at": "2026-12-09T11:59:00Z"}, now="2026-12-09T12:00:00Z")
    future = monitor_guardrails({"spent": "1", "max_cost": "50", "capacity_ok": True, "observed_at": "2026-12-09T13:00:00Z", "max_age_seconds": 3600}, now=now)
    assert future["status"] == "paused"
    assert "protection_data_future" in future["reasons"]


def test_inconclusive_small_or_deviant_data_does_not_claim_success():
    plan = draft_experiment(**experiment())
    result = evaluate_experiment({**plan, "minimum_samples": 100}, sample_count=5, evidence_refs=["ev-result"], observed_effect="positive")
    assert result["result"] == "inconclusive"
    assert result["causal_claim"] is False
    assert "sample_size" in result["missing_data"]
    deviant = evaluate_experiment({**plan, "minimum_samples": 1}, sample_count=10, evidence_refs=["ev-result"], observed_effect="positive", deviation=True)
    assert deviant["result"] == "inconclusive"
    assert "design_deviation" in deviant["missing_data"]
    normalized = evaluate_experiment({**plan, "minimum_samples": 1}, sample_count=10,
                                     evidence_refs=["ev-result"], observed_effect=" positive ")
    assert normalized["result"] == "favorable"
    with pytest.raises(ExperimentError, match="observed_effect_invalid"):
        evaluate_experiment(plan, sample_count=10, evidence_refs=["ev-result"], observed_effect=[])
    design_normalized = evaluate_experiment({**plan, "design": " controlled ", "minimum_samples": 1},
                                             sample_count=10, evidence_refs=["ev-result"], observed_effect="positive")
    assert design_normalized["causal_claim"] is True
    with pytest.raises(ExperimentError, match="experiment_id_required"):
        evaluate_experiment({"decision_rules": [{}], "design": "controlled", "version": "v1"},
                            sample_count=1, evidence_refs=["ev"], observed_effect="positive")


def test_mature_controlled_result_preserves_original_rules():
    plan = draft_experiment(**experiment())
    result = evaluate_experiment({**plan, "minimum_samples": 2}, sample_count=3, evidence_refs=["ev-result"], observed_effect="positive")
    assert result["result"] == "favorable"
    assert result["causal_claim"] is True
    assert result["decision_rules"] == plan["decision_rules"]
    assert result["evidence_refs"] == ["ev-design", "ev-result"]
    plan["decision_rules"][0]["if"] = "changed"
    assert result["decision_rules"][0]["if"] == "positive"


@pytest.mark.parametrize("kwargs,code", [
    ({"design": "magic"}, "experiment_design_invalid"),
    ({"population": []}, "experiment_population_required"),
    ({"decision_rules": []}, "experiment_decision_rules_required"),
])
def test_experiment_contract_rejects_invalid_shapes(kwargs, code):
    with pytest.raises(ExperimentError, match=code):
        draft_experiment(**experiment(**kwargs))


def test_experiment_normalizes_refs_and_population():
    result = draft_experiment(**experiment(
        design=" controlled ", population=[" p-1 ", "p-1"],
        intervention_proposal_ref=" prop-1 ", budget_policy_ref=" policy-1 ",
        evidence_refs=[" ev-2 ", "ev-1", "ev-2"],
    ))
    assert result["design"] == "controlled"
    assert result["population"] == ["p-1"]
    assert result["intervention_proposal_ref"] == "prop-1"
    assert result["budget_policy_ref"] == "policy-1"
    assert result["evidence_refs"] == ["ev-2", "ev-1"]
    source_guardrails = [{"name": "max_cost", "meta": {"unit": "BRL"}}]
    source_rules = [{"if": "positive", "then": {"action": "maintain"}}]
    isolated = draft_experiment(**experiment(guardrails=source_guardrails, decision_rules=source_rules))
    source_guardrails[0]["meta"]["unit"] = "USD"
    source_rules[0]["then"]["action"] = "stop"
    assert isolated["guardrails"][0]["meta"]["unit"] == "BRL"
    assert isolated["decision_rules"][0]["then"]["action"] == "maintain"


@pytest.mark.parametrize("kwargs,code", [
    ({"design": []}, "experiment_design_invalid"),
    ({"evidence_refs": [None]}, "evidence_refs_invalid"),
    ({"intervention_proposal_ref": 1}, "intervention_proposal_ref_invalid"),
    ({"budget_policy_ref": {}}, "budget_policy_ref_invalid"),
])
def test_experiment_rejects_non_textual_contract_inputs(kwargs, code):
    with pytest.raises(ExperimentError, match=code):
        draft_experiment(**experiment(**kwargs))
