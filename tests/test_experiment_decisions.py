import pytest

from team_amazon.experiment_decisions import ExperimentDecisionError, record_experiment_decision
from team_amazon.experiments import draft_experiment, evaluate_experiment


def experiment(**overrides):
    value = {
        "experiment_id": "exp-1", "hypothesis": "Título melhora conversão", "design": "controlled",
        "population": ["p-1"], "intervention_proposal_ref": "prop-1", "primary_metric": "conversion_rate",
        "guardrails": [{"name": "max_cost", "value": "50"}], "baseline_ref": "baseline-1",
        "decision_rules": [{"if": "positive", "then": "maintain"}], "budget_policy_ref": "policy-1",
        "version": "v1", "evidence_refs": ["ev-design"],
    }
    value.update(overrides)
    return draft_experiment(**value)


def evaluation(plan, **overrides):
    value = evaluate_experiment({**plan, "minimum_samples": 2}, sample_count=3, evidence_refs=["ev-result"], observed_effect="positive")
    value.update(overrides)
    return value


def test_favorable_evaluation_creates_version_bound_decision_record():
    plan = experiment()
    result = record_experiment_decision(experiment=plan, evaluation=evaluation(plan), decision_id="dec-1",
                                        reviewer_id="reviewer-1", decision="maintain", rationale="Métrica compatível")
    assert result["status"] == "closed"
    assert result["experiment_id"] == "exp-1" and result["version"] == "v1"
    # Decision records retain both the original design provenance and the
    # evaluation receipt; dropping the design reference would break auditability.
    assert result["evidence_refs"] == ["ev-design", "ev-result"]
    assert result["external_mutation"] == "not_executed"


def test_inconclusive_evaluation_cannot_close_with_maintain_or_stop():
    plan = experiment()
    inconclusive = evaluation(plan, result="inconclusive")
    with pytest.raises(ExperimentDecisionError, match="inconclusive_decision_requires_review"):
        record_experiment_decision(experiment=plan, evaluation=inconclusive, decision_id="d", reviewer_id="r",
                                   decision="maintain", rationale="sem dados")
    result = record_experiment_decision(experiment=plan, evaluation=inconclusive, decision_id="d", reviewer_id="r",
                                        decision="collect_more_data", rationale="Amostra curta")
    assert result["status"] == "evaluating" and result["next_action"] == "collect_more_data_or_review"


def test_stale_version_or_identity_cannot_be_recorded():
    plan = experiment()
    with pytest.raises(ExperimentDecisionError, match="experiment_version_stale"):
        record_experiment_decision(experiment=plan, evaluation=evaluation(plan, version="v2"), decision_id="d",
                                   reviewer_id="r", decision="maintain", rationale="x")
    with pytest.raises(ExperimentDecisionError, match="experiment_identity_mismatch"):
        record_experiment_decision(experiment=plan, evaluation=evaluation(plan, experiment_id="other"), decision_id="d",
                                   reviewer_id="r", decision="maintain", rationale="x")


def test_decision_preserves_original_rules_and_causal_claim_limit():
    plan = experiment()
    result = record_experiment_decision(experiment=plan, evaluation=evaluation(plan, causal_claim=True), decision_id="d",
                                        reviewer_id="r", decision="revise", rationale="Ajustar hipótese")
    assert result["decision_rules"] == plan["decision_rules"]
    assert result["causal_claim"] is True
    assert result["decision"] == "revise"


def test_favorable_stop_requires_warning_but_is_recorded():
    plan = experiment()
    result = record_experiment_decision(experiment=plan, evaluation=evaluation(plan), decision_id="d",
                                        reviewer_id="r", decision="stop", rationale="Risco operacional")
    assert result["status"] == "closed"
    assert result["review_warnings"]


@pytest.mark.parametrize("kwargs,code", [
    ({"decision": "launch"}, "decision_invalid"),
    ({"rationale": ""}, "rationale_required"),
])
def test_decision_shape_errors_are_stable(kwargs, code):
    plan = experiment()
    values = {"experiment": plan, "evaluation": evaluation(plan), "decision_id": "d", "reviewer_id": "r",
              "decision": "maintain", "rationale": "ok"}
    values.update(kwargs)
    with pytest.raises(ExperimentDecisionError, match=code):
        record_experiment_decision(**values)
