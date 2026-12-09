import pytest

from team_amazon.case_lifecycle import (CaseLifecycleError, add_case_task, open_case,
                                        record_finding, transition_case)


CONTEXT = {"operation_id": "op-1", "account_id": "acct-1", "marketplace_id": "mkt-1"}


def case(**overrides):
    value = open_case(case_id="case-1", context=CONTEXT, issue="Baixa visitação",
                      hypotheses=["Oferta pode estar indisponível", "Dados de tráfego podem estar ausentes"],
                      product_ids=["prod-1"], period={"from": "2026-12-01", "to": "2026-12-08"},
                      evidence_refs=["ev-report"], idempotency_key="cmd-1", correlation_id="corr-1",
                      actor_id="operator-1")
    value.update(overrides)
    return value


def test_open_case_keeps_hypotheses_unconfirmed_and_emits_contextual_event():
    result = case()
    assert result["status"] == "detected" and result["verified"] is False
    assert all(item["classification"] == "hypothesis" for item in result["hypotheses"])
    assert result["events"][0]["kind"] == "CaseCreated"
    assert result["events"][0]["correlation_id"] == "corr-1"
    assert result["external_mutation"] == "not_executed"


def test_repeated_idempotency_or_open_recurrence_returns_existing_case():
    current = case()
    duplicate = open_case(case_id="case-2", context=CONTEXT, issue="Baixa visitação",
                          hypotheses=["Outra hipótese"], product_ids=["prod-1"],
                          period={"from": "2026-12-01", "to": "2026-12-08"}, evidence_refs=[],
                          idempotency_key="cmd-new", correlation_id="corr-2", actor_id="operator-2",
                          existing_cases=[current])
    assert duplicate["deduplicated"] is True
    assert duplicate["duplicate_of"] == "case-1"

    same_key = open_case(case_id="case-3", context=CONTEXT, issue="Different text",
                         hypotheses=["H"], idempotency_key="cmd-1", correlation_id="corr-3",
                         actor_id="operator-3", existing_cases=[current])
    assert same_key["duplicate_of"] == "case-1"


def test_tasks_require_responsible_criterion_and_reject_dependency_cycles():
    current = add_case_task(case(), task_id="task-finance", title="Conferir margem", assignee="finance",
                            criterion="Margem observada", correlation_id="corr-task")
    blocked = add_case_task(current, task_id="task-ads", title="Revisar exposição", assignee="ads",
                            criterion="Exposição reconciliada", depends_on=["task-finance"], correlation_id="corr-task-2")
    assert blocked["tasks"][0]["status"] == "ready"
    assert blocked["tasks"][1]["status"] == "blocked"
    with pytest.raises(CaseLifecycleError, match="dependency_cycle"):
        add_case_task(blocked, task_id="task-cycle", title="Cycle", assignee="ops", criterion="done",
                      depends_on=["task-ads", "task-cycle"], correlation_id="corr-cycle")
    with pytest.raises(CaseLifecycleError, match="dependency_unknown"):
        add_case_task(current, task_id="task-unknown", title="Unknown", assignee="ops", criterion="done",
                      depends_on=["not-present"], correlation_id="corr-unknown")


def test_finding_requires_evidence_for_confirmation_and_preserves_hypothesis_status():
    with pytest.raises(CaseLifecycleError, match="confirmation_evidence_required"):
        record_finding(case(), hypothesis_id="hyp-1", classification="confirmed", explanation="Looks true",
                       evidence_refs=[], correlation_id="corr-find", actor_id="analyst-1")
    result = record_finding(case(), hypothesis_id="hyp-1", classification="confirmed", explanation="Readback supports it",
                            evidence_refs=["ev-readback"], correlation_id="corr-find", actor_id="analyst-1")
    assert result["hypotheses"][0]["classification"] == "confirmed"
    assert result["hypotheses"][0]["evidence_refs"] == ["ev-readback"]
    assert result["events"][-1]["kind"] == "FindingRecorded"


def test_case_transition_requires_version_reason_and_completion_evidence():
    investigating = transition_case(case(), target_status="investigating", expected_version=1,
                                    actor_id="analyst-1", correlation_id="corr-transition")
    verification = transition_case(
        transition_case(investigating, target_status="prepared", expected_version=2,
                        actor_id="analyst-1", correlation_id="corr-prepared"),
        target_status="executing", expected_version=3, actor_id="operator-1", correlation_id="corr-execute")
    verification = transition_case(verification, target_status="verification", expected_version=4,
                                   actor_id="operator-1", correlation_id="corr-verify")
    with pytest.raises(CaseLifecycleError, match="missing_completion_evidence"):
        transition_case(verification, target_status="completed", expected_version=5,
                        actor_id="reviewer-1", correlation_id="corr-close")
    completed = transition_case(verification, target_status="completed", expected_version=5,
                                actor_id="reviewer-1", correlation_id="corr-close", evidence_refs=["ev-final"])
    assert completed["verified"] is True and completed["status"] == "completed"
    assert completed["events"][-1]["evidence_refs"] == ["ev-final"]


def test_invalid_transition_and_stale_version_fail_closed():
    with pytest.raises(CaseLifecycleError, match="invalid_transition"):
        transition_case(case(), target_status="completed", expected_version=1,
                        actor_id="operator-1", correlation_id="corr-invalid", evidence_refs=["ev"])
    with pytest.raises(CaseLifecycleError, match="concurrent_update"):
        transition_case(case(), target_status="investigating", expected_version=2,
                        actor_id="operator-1", correlation_id="corr-stale")
    with pytest.raises(CaseLifecycleError, match="transition_reason_required"):
        transition_case(case(), target_status="cancelled", expected_version=1,
                        actor_id="operator-1", correlation_id="corr-cancel")
