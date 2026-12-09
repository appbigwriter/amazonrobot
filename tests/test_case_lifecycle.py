import pytest

from team_amazon.case_lifecycle import (CaseLifecycleError, add_case_task, close_case, link_case_evidence,
                                        open_case, paginate_case_timeline, prepare_case_dispatch,
                                        prepare_recurrence_follow_up, prioritize_case_task, record_case_recurrence,
                                        record_finding, reopen_case, transition_case, update_case_task,
                                        validate_case_evidence_refs)
from team_amazon.case_lifecycle import verify_case_task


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


def test_strict_idempotency_rejects_changed_case_payload():
    current = case()
    same = open_case(case_id="case-2", context=CONTEXT, issue=current["issue"],
                     hypotheses=[item["text"] for item in current["hypotheses"]],
                     product_ids=current["product_ids"], period=current["period"],
                     evidence_refs=current["evidence_refs"], idempotency_key=current["idempotency_key"],
                     correlation_id="corr-retry", actor_id="operator-2", existing_cases=[current],
                     strict_idempotency=True)
    assert same["deduplicated"] is True
    with pytest.raises(CaseLifecycleError, match="idempotency_payload_conflict"):
        open_case(case_id="case-3", context=CONTEXT, issue=current["issue"],
                  hypotheses=[item["text"] for item in current["hypotheses"]],
                  product_ids=current["product_ids"], period=current["period"],
                  evidence_refs=["different-evidence"], idempotency_key=current["idempotency_key"],
                  correlation_id="corr-conflict", actor_id="operator-3", existing_cases=[current],
                  strict_idempotency=True)
    with pytest.raises(CaseLifecycleError, match="strict_idempotency_invalid"):
        open_case(case_id="case-4", context=CONTEXT, issue="x", hypotheses=["h"],
                  idempotency_key="cmd-x", correlation_id="corr", actor_id="operator",
                  strict_idempotency="yes")


def test_strict_open_recurrence_rejects_changed_hypothesis_or_evidence_payload():
    current = case()
    with pytest.raises(CaseLifecycleError, match="recurrence_payload_conflict"):
        open_case(case_id="case-5", context=CONTEXT, issue=current["issue"],
                  hypotheses=["Outra hipótese"], product_ids=current["product_ids"], period=current["period"],
                  evidence_refs=current["evidence_refs"], idempotency_key="new-command",
                  correlation_id="corr-conflict", actor_id="operator-5", existing_cases=[current],
                  strict_idempotency=True)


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


def test_evidence_link_preserves_source_period_and_quarantine_cannot_confirm():
    quarantined = link_case_evidence(
        case(), hypothesis_id="hyp-1",
        evidence={"evidence_id": "upload-1", "source_type": "application/pdf", "source_ref": "upload/ref",
                  "observed_at": "2026-12-09T10:00:00Z", "collected_at": "2026-12-09T10:01:00Z",
                  "period": {"from": "2026-12-01", "to": "2026-12-08"}, "status": "quarantined"},
        correlation_id="corr-evidence", actor_id="operator-1")
    assert quarantined["evidence_links"][0]["usable"] is False
    assert "evidence:upload-1:validation" in quarantined["missing_data"]
    assert quarantined["events"][-1]["kind"] == "EvidenceLinked"
    with pytest.raises(CaseLifecycleError, match="evidence_not_usable"):
        record_finding(quarantined, hypothesis_id="hyp-1", classification="confirmed",
                       explanation="Quarantine não é comprovação", evidence_refs=["upload-1"],
                       correlation_id="corr-find", actor_id="analyst-1")


def test_evidence_link_requires_source_and_deduplicates_ids():
    with pytest.raises(CaseLifecycleError, match="evidence_source_ref_required"):
        link_case_evidence(case(), hypothesis_id="hyp-1",
                           evidence={"evidence_id": "upload-1", "source_type": "text/csv",
                                     "observed_at": "2026-12-09T10:00:00Z"},
                           correlation_id="corr-evidence", actor_id="operator-1")
    active = link_case_evidence(case(), hypothesis_id="hyp-1",
                                evidence={"evidence_id": "upload-1", "source_type": "text/csv",
                                          "source_ref": "upload/ref", "observed_at": "2026-12-09T10:00:00Z"},
                                correlation_id="corr-evidence", actor_id="operator-1")
    with pytest.raises(CaseLifecycleError, match="evidence_duplicate"):
        link_case_evidence(active, hypothesis_id="hyp-1",
                           evidence={"evidence_id": "upload-1", "source_type": "text/csv",
                                     "source_ref": "upload/ref2", "observed_at": "2026-12-09T10:00:00Z"},
                           correlation_id="corr-evidence-2", actor_id="operator-1")


def test_strict_case_evidence_validation_requires_linked_usable_scoped_refs():
    current = case()
    with pytest.raises(CaseLifecycleError, match="evidence_not_linked"):
        validate_case_evidence_refs(current, ["unknown-ref"])
    linked = link_case_evidence(current, hypothesis_id="hyp-1",
                                evidence={"evidence_id": "linked-1", "source_type": "text/csv",
                                          "source_ref": "upload/ref", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active", "operation_id": "op-1"},
                                correlation_id="corr-evidence", actor_id="operator-1")
    assert validate_case_evidence_refs(linked, ["linked-1"])["status"] == "usable"
    with pytest.raises(CaseLifecycleError, match="evidence_scope_denied"):
        validate_case_evidence_refs({**linked, "evidence_links": [{**linked["evidence_links"][0],
                                                                      "operation_id": "other"}]}, ["linked-1"])
    quarantined = link_case_evidence(current, hypothesis_id="hyp-1",
                                     evidence={"evidence_id": "q-1", "source_type": "text/csv",
                                               "source_ref": "upload/q", "observed_at": "2026-12-09T10:00:00Z",
                                               "status": "quarantined"},
                                     correlation_id="corr-q", actor_id="operator-1")
    with pytest.raises(CaseLifecycleError, match="evidence_not_usable"):
        validate_case_evidence_refs(quarantined, ["q-1"])
    missing = validate_case_evidence_refs(current, [])
    assert missing["status"] == "missing" and missing["external_mutation"] is False


def test_evidence_link_preserves_and_checks_optional_context_scope():
    with pytest.raises(CaseLifecycleError, match="evidence_scope_denied"):
        link_case_evidence(case(), hypothesis_id="hyp-1",
                           evidence={"evidence_id": "foreign-scope", "source_type": "text/csv",
                                     "source_ref": "upload/foreign", "observed_at": "2026-12-09T10:00:00Z",
                                     "operation_id": "other"}, correlation_id="corr", actor_id="operator-1")
    linked = link_case_evidence(case(), hypothesis_id="hyp-1",
                                evidence={"evidence_id": "same-scope", "source_type": "text/csv",
                                          "source_ref": "upload/same", "observed_at": "2026-12-09T10:00:00Z",
                                          "operation_id": "op-1", "account_id": "acct-1", "marketplace_id": "mkt-1"},
                                correlation_id="corr", actor_id="operator-1")
    assert linked["evidence_links"][0]["operation_id"] == "op-1"
    assert validate_case_evidence_refs(linked, ["same-scope"])["status"] == "usable"


def test_strict_finding_rejects_evidence_linked_to_another_hypothesis():
    linked = link_case_evidence(case(), hypothesis_id="hyp-2",
                                evidence={"evidence_id": "other-hypothesis", "source_type": "text/csv",
                                          "source_ref": "upload/other-hypothesis", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active"}, correlation_id="corr", actor_id="operator-1")
    with pytest.raises(CaseLifecycleError, match="evidence_hypothesis_mismatch"):
        record_finding(linked, hypothesis_id="hyp-1", classification="confirmed",
                       explanation="Vínculo pertence a outra hipótese", evidence_refs=["other-hypothesis"],
                       correlation_id="corr-find", actor_id="analyst-1", strict_evidence=True)
    with pytest.raises(CaseLifecycleError, match="hypothesis_not_found"):
        validate_case_evidence_refs(linked, ["other-hypothesis"], hypothesis_id="missing-hypothesis")


def test_strict_evidence_flag_integrates_with_finding_and_case_transition():
    with pytest.raises(CaseLifecycleError, match="evidence_not_linked"):
        record_finding(case(), hypothesis_id="hyp-1", classification="confirmed",
                       explanation="Sem vínculo local", evidence_refs=["unknown-ref"],
                       correlation_id="corr-find", actor_id="analyst-1", strict_evidence=True)
    linked = link_case_evidence(case(), hypothesis_id="hyp-1",
                                evidence={"evidence_id": "linked-1", "source_type": "text/csv",
                                          "source_ref": "upload/ref", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active"},
                                correlation_id="corr-link", actor_id="operator-1")
    found = record_finding(linked, hypothesis_id="hyp-1", classification="confirmed",
                           explanation="Vínculo local confirmado", evidence_refs=["linked-1"],
                           correlation_id="corr-find", actor_id="analyst-1", strict_evidence=True)
    assert found["hypotheses"][0]["classification"] == "confirmed"
    assert found["evidence_validation"] == "strict"
    with pytest.raises(CaseLifecycleError, match="strict_evidence_invalid"):
        transition_case(linked, target_status="investigating", expected_version=2,
                        actor_id="analyst-1", correlation_id="corr-transition", strict_evidence="yes")
    legacy = transition_case(case(), target_status="investigating", expected_version=1,
                             actor_id="analyst-1", correlation_id="corr-legacy")
    assert legacy["evidence_validation"] == "legacy"


def test_strict_evidence_flag_integrates_with_task_completion_and_verification():
    linked = link_case_evidence(case(), hypothesis_id="hyp-1",
                                evidence={"evidence_id": "linked-task", "source_type": "text/csv",
                                          "source_ref": "upload/task", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active"},
                                correlation_id="corr-link", actor_id="operator-1")
    planned = add_case_task(linked, task_id="task-a", title="A", assignee="ops", criterion="A",
                            correlation_id="corr-task")
    with pytest.raises(CaseLifecycleError, match="evidence_not_linked"):
        update_case_task(planned, task_id="task-a", target_status="completed", expected_version=3,
                         actor_id="ops", correlation_id="corr-done", evidence_refs=["unknown"],
                         strict_evidence=True)
    started = update_case_task(planned, task_id="task-a", target_status="in_progress", expected_version=3,
                               actor_id="ops", correlation_id="corr-start")
    completed = update_case_task(started, task_id="task-a", target_status="completed", expected_version=4,
                                 actor_id="ops", correlation_id="corr-done", evidence_refs=["linked-task"],
                                 strict_evidence=True)
    verified = verify_case_task(completed, task_id="task-a", observed_status="confirmed", criterion_met=True,
                                evidence_refs=["linked-task"], expected_version=5, actor_id="reviewer",
                                correlation_id="corr-verify", strict_evidence=True)
    assert verified["tasks"][0]["verified"] is True and verified["evidence_validation"] == "strict"


def test_auxiliary_case_mutations_support_optimistic_version_checks():
    current = case()
    with pytest.raises(CaseLifecycleError, match="concurrent_update"):
        add_case_task(current, task_id="task-stale", title="Stale", assignee="ops", criterion="done",
                      correlation_id="corr", expected_version=2)
    task = add_case_task(current, task_id="task-1", title="Task", assignee="ops", criterion="done",
                         correlation_id="corr", expected_version=1)
    with pytest.raises(CaseLifecycleError, match="concurrent_update"):
        record_finding(task, hypothesis_id="hyp-1", classification="hypothesis", explanation="Still open",
                       evidence_refs=[], correlation_id="corr", actor_id="analyst", expected_version=1)
    with pytest.raises(CaseLifecycleError, match="concurrent_update"):
        link_case_evidence(task, hypothesis_id="hyp-1",
                           evidence={"evidence_id": "ev-1", "source_type": "text/csv", "source_ref": "r",
                                     "observed_at": "2026-12-09T10:00:00Z"}, correlation_id="corr", actor_id="ops",
                           expected_version=1)


def test_case_mutations_fail_closed_when_context_scope_is_incomplete():
    malformed = {**case(), "context": {"operation_id": "op-1", "account_id": "acct-1"}}
    with pytest.raises(CaseLifecycleError, match="marketplace_id_required"):
        add_case_task(malformed, task_id="task-1", title="Task", assignee="ops", criterion="done", correlation_id="corr")
    with pytest.raises(CaseLifecycleError, match="marketplace_id_required"):
        transition_case(malformed, target_status="investigating", expected_version=1,
                        actor_id="ops", correlation_id="corr")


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
                                actor_id="reviewer-1", correlation_id="corr-close", evidence_refs=["ev-final"],
                                resolution_summary="Readback confirmou a correção")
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


def test_close_and_reopen_preserve_resolution_and_require_recurrence_evidence():
    verification = case(status="verification", version=1)
    with pytest.raises(CaseLifecycleError, match="reopen_requires_completed"):
        reopen_case(verification, expected_version=1, actor_id="reviewer-1", correlation_id="corr-reopen",
                    reason="Recorrência", evidence_refs=["ev-recurrence"])
    closed = close_case(verification, expected_version=1, actor_id="reviewer-1", correlation_id="corr-close",
                        resolution_summary="Critério conferido em readback", evidence_refs=["ev-final"])
    assert closed["status"] == "completed" and closed["resolution"]["summary"].startswith("Critério")
    assert closed["events"][-1]["kind"] == "CaseClosed"
    with pytest.raises(CaseLifecycleError, match="reopen_evidence_required"):
        reopen_case(closed, expected_version=2, actor_id="operator-1", correlation_id="corr-reopen",
                    reason="Recorrência", evidence_refs=[])
    reopened = reopen_case(closed, expected_version=2, actor_id="operator-1", correlation_id="corr-reopen",
                           reason="O problema voltou após nova leitura", evidence_refs=["ev-recurrence"])
    assert reopened["status"] == "investigating" and reopened["verified"] is False
    assert reopened["resolution"]["evidence_refs"] == ["ev-final"]
    assert reopened["events"][-1]["kind"] == "CaseReopened"


def test_close_rejects_pending_tasks_and_missing_resolution_summary():
    with pytest.raises(CaseLifecycleError, match="resolution_summary_required"):
        close_case(case(status="verification", version=1), expected_version=1, actor_id="reviewer-1",
                   correlation_id="corr-close", resolution_summary="", evidence_refs=["ev-final"])
    pending = case(status="verification", version=1, tasks=[{"task_id": "task-1", "status": "ready"}])
    with pytest.raises(CaseLifecycleError, match="tasks_pending"):
        close_case(pending, expected_version=1, actor_id="reviewer-1", correlation_id="corr-close",
                   resolution_summary="Critério conferido", evidence_refs=["ev-final"])


def test_task_completion_with_evidence_releases_blocked_dependent():
    planned = add_case_task(case(), task_id="task-a", title="Conferir catálogo", assignee="catalog",
                            criterion="Atributo conferido", correlation_id="corr-a")
    planned = add_case_task(planned, task_id="task-b", title="Preparar proposta", assignee="content",
                            criterion="Proposta revisável", depends_on=["task-a"], correlation_id="corr-b")
    assert planned["version"] == 3 and planned["tasks"][1]["status"] == "blocked"
    started = update_case_task(planned, task_id="task-a", target_status="in_progress", expected_version=3,
                               actor_id="operator-1", correlation_id="corr-start")
    completed = update_case_task(started, task_id="task-a", target_status="completed", expected_version=4,
                                 actor_id="operator-1", correlation_id="corr-done", evidence_refs=["ev-a"])
    assert completed["tasks"][0]["completion_evidence_refs"] == ["ev-a"]
    assert completed["tasks"][1]["status"] == "blocked"
    assert completed["events"][-1]["kind"] == "TaskTransitioned"
    verified = verify_case_task(completed, task_id="task-a", observed_status="confirmed", criterion_met=True,
                                evidence_refs=["ev-a-verify"], expected_version=5, actor_id="reviewer-1",
                                correlation_id="corr-verify")
    assert verified["tasks"][0]["verified"] is True and verified["tasks"][1]["status"] == "ready"
    assert verified["events"][-1]["kind"] == "TaskVerificationRecorded"


def test_task_transition_rejects_pending_dependency_missing_evidence_and_stale_version():
    planned = add_case_task(case(), task_id="task-a", title="A", assignee="ops", criterion="A", correlation_id="corr-a")
    planned = add_case_task(planned, task_id="task-b", title="B", assignee="ops", criterion="B",
                            depends_on=["task-a"], correlation_id="corr-b")
    with pytest.raises(CaseLifecycleError, match="dependency_pending"):
        update_case_task(planned, task_id="task-b", target_status="in_progress", expected_version=3,
                         actor_id="ops", correlation_id="corr")
    with pytest.raises(CaseLifecycleError, match="task_completion_evidence_required"):
        update_case_task(planned, task_id="task-a", target_status="completed", expected_version=3,
                         actor_id="ops", correlation_id="corr")
    with pytest.raises(CaseLifecycleError, match="concurrent_update"):
        update_case_task(planned, task_id="task-a", target_status="in_progress", expected_version=2,
                         actor_id="ops", correlation_id="corr")


def test_task_blocking_requires_reason_and_terminal_case_rejects_updates():
    planned = add_case_task(case(), task_id="task-a", title="A", assignee="ops", criterion="A", correlation_id="corr-a")
    with pytest.raises(CaseLifecycleError, match="task_reason_required"):
        update_case_task(planned, task_id="task-a", target_status="blocked", expected_version=2,
                         actor_id="ops", correlation_id="corr")
    closed = case(status="completed", version=2)
    with pytest.raises(CaseLifecycleError, match="case_terminal"):
        update_case_task(closed, task_id="task-a", target_status="in_progress", expected_version=2,
                         actor_id="ops", correlation_id="corr")


def test_terminal_case_cannot_receive_new_tasks_without_reopen():
    for status in ("completed", "cancelled"):
        with pytest.raises(CaseLifecycleError, match="case_terminal"):
            add_case_task(case(status=status, version=2), task_id="task-new", title="New",
                          assignee="ops", criterion="Readback", correlation_id="corr")


def test_terminal_case_cannot_reclassify_hypothesis_without_reopen():
    for status in ("completed", "cancelled"):
        with pytest.raises(CaseLifecycleError, match="case_terminal"):
            record_finding(case(status=status, version=2), hypothesis_id="hyp-1",
                           classification="discarded", explanation="Nova leitura",
                           evidence_refs=["ev-new"], correlation_id="corr", actor_id="analyst")


def test_terminal_case_dispatch_projection_never_exposes_work():
    for status in ("completed", "cancelled"):
        plan = prepare_case_dispatch(case(status=status, version=2, tasks=[
            {"task_id": "task-ready", "status": "ready", "depends_on": []},
        ]), correlation_id="corr")
        assert plan["status"] == "terminal"
        assert plan["dispatchable_task_ids"] == []
        assert plan["authorization_required"] is False


def test_task_verification_keeps_unknown_or_partial_pending_and_requires_readback():
    planned = add_case_task(case(), task_id="task-a", title="A", assignee="ops", criterion="A", correlation_id="corr-a")
    completed = update_case_task(planned, task_id="task-a", target_status="completed", expected_version=2,
                                 actor_id="ops", correlation_id="corr-done", evidence_refs=["ev-a"])
    with pytest.raises(CaseLifecycleError, match="verification_evidence_required"):
        verify_case_task(completed, task_id="task-a", observed_status="partial", criterion_met=False,
                         evidence_refs=[], expected_version=3, actor_id="reviewer", correlation_id="corr")
    unknown = verify_case_task(completed, task_id="task-a", observed_status="unknown", criterion_met=None,
                               evidence_refs=[], expected_version=3, actor_id="reviewer", correlation_id="corr-unknown")
    assert unknown["tasks"][0]["verified"] is False
    assert unknown["verification_missing_data"] == ["verification_readback"]


def test_close_requires_verified_tasks_and_verification_conflicts_fail():
    pending = case(status="verification", version=1, tasks=[{"task_id": "task-1", "status": "completed", "verified": False}])
    with pytest.raises(CaseLifecycleError, match="tasks_pending"):
        close_case(pending, expected_version=1, actor_id="reviewer", correlation_id="corr-close",
                   resolution_summary="Critério", evidence_refs=["ev-final"])
    completed = case(status="completed", version=2, tasks=[])
    with pytest.raises(CaseLifecycleError, match="case_terminal"):
        verify_case_task(completed, task_id="task-1", observed_status="confirmed", criterion_met=True,
                         evidence_refs=["ev"], expected_version=2, actor_id="reviewer", correlation_id="corr")


def test_task_prioritization_is_bounded_auditable_and_does_not_dispatch():
    planned = add_case_task(case(), task_id="task-a", title="A", assignee="ops", criterion="A", correlation_id="corr-a")
    prioritized = prioritize_case_task(planned, task_id="task-a", expected_version=2, impact=1.0, urgency=0.8,
                                       confidence=0.7, cost=0.1, effort=0.2, criticality=1.0,
                                       actor_id="manager", correlation_id="corr-priority")
    task = prioritized["tasks"][0]
    assert task["priority"] == 900 and task["priority_inputs"]["criticality"] == 1.0
    assert prioritized["events"][-1]["kind"] == "TaskPrioritized"
    with pytest.raises(CaseLifecycleError, match="priority_input_invalid"):
        prioritize_case_task(prioritized, task_id="task-a", expected_version=3, impact=float("nan"), urgency=0,
                             confidence=0, cost=0, effort=0, actor_id="manager", correlation_id="corr")


def test_recurrence_is_evidence_bound_idempotent_and_does_not_auto_reopen():
    current = case(status="completed", version=1)
    recorded = record_case_recurrence(current, recurrence_key="low-traffic-2026-12", reason="Problema voltou",
                                       evidence_refs=["ev-recurrence"], expected_version=1, actor_id="operator-1",
                                       correlation_id="corr-recurrence")
    assert recorded["version"] == 2 and recorded["status"] == "completed"
    assert recorded["recurrences"][0]["case_status_unchanged"] is True
    repeated = record_case_recurrence(recorded, recurrence_key="low-traffic-2026-12", reason="Duplicado",
                                      evidence_refs=["ev-recurrence"], expected_version=2, actor_id="operator-1",
                                      correlation_id="corr-recurrence-2")
    assert repeated["deduplicated_recurrence"] is True and repeated["version"] == 2
    with pytest.raises(CaseLifecycleError, match="recurrence_payload_conflict"):
        record_case_recurrence(recorded, recurrence_key="low-traffic-2026-12", reason="Duplicado",
                               evidence_refs=["different-evidence"], expected_version=2,
                               actor_id="operator-1", correlation_id="corr-recurrence-3")
    with pytest.raises(CaseLifecycleError, match="recurrence_evidence_required"):
        record_case_recurrence(recorded, recurrence_key="new", reason="Sem fonte", evidence_refs=[], expected_version=2,
                               actor_id="operator-1", correlation_id="corr")


def test_strict_recurrence_requires_locally_linked_evidence():
    current = case(status="completed", version=1)
    with pytest.raises(CaseLifecycleError, match="evidence_not_linked"):
        record_case_recurrence(current, recurrence_key="strict", reason="Retorno observado",
                               evidence_refs=["unknown"], expected_version=1, actor_id="operator-1",
                               correlation_id="corr-strict", strict_evidence=True)
    linked = link_case_evidence(current, hypothesis_id="hyp-1",
                                evidence={"evidence_id": "recurrence-proof", "source_type": "text/csv",
                                          "source_ref": "upload/recurrence", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active"},
                                correlation_id="corr-link", actor_id="operator-1")
    recorded = record_case_recurrence(linked, recurrence_key="strict", reason="Retorno observado",
                                      evidence_refs=["recurrence-proof"], expected_version=2,
                                      actor_id="operator-1", correlation_id="corr-strict",
                                      strict_evidence=True)
    assert recorded["recurrences"][0]["evidence_refs"] == ["recurrence-proof"]


def test_strict_recurrence_follow_up_revalidates_retention_state():
    current = case(status="completed", version=1)
    linked = link_case_evidence(current, hypothesis_id="hyp-1",
                                evidence={"evidence_id": "follow-up-proof", "source_type": "text/csv",
                                          "source_ref": "upload/follow-up", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active"},
                                correlation_id="corr-link", actor_id="operator-1")
    recorded = record_case_recurrence(linked, recurrence_key="follow-up-strict", reason="Retorno observado",
                                      evidence_refs=["follow-up-proof"], expected_version=2,
                                      actor_id="operator-1", correlation_id="corr-recurrence",
                                      strict_evidence=True)
    archived = {**recorded, "evidence_links": [{**recorded["evidence_links"][0], "status": "archived"}]}
    with pytest.raises(CaseLifecycleError, match="evidence_not_usable"):
        prepare_recurrence_follow_up(archived, recurrence_key="follow-up-strict", owner_id="operator-2",
                                     next_action="Revalidar", expected_version=3, actor_id="manager",
                                     correlation_id="corr-follow-up", strict_evidence=True)
    planned = prepare_recurrence_follow_up(recorded, recurrence_key="follow-up-strict", owner_id="operator-2",
                                           next_action="Revalidar", expected_version=3, actor_id="manager",
                                           correlation_id="corr-follow-up", strict_evidence=True)
    assert planned["recurrences"][0]["follow_up"]["status"] == "planned"
    repeated = prepare_recurrence_follow_up(planned, recurrence_key="follow-up-strict", owner_id="operator-2",
                                            next_action="Revalidar", expected_version=4, actor_id="manager",
                                            correlation_id="corr-follow-up-retry", strict_evidence=True)
    assert repeated["deduplicated_follow_up"] is True
    with pytest.raises(CaseLifecycleError, match="recurrence_follow_up_payload_conflict"):
        prepare_recurrence_follow_up(planned, recurrence_key="follow-up-strict", owner_id="different-owner",
                                     next_action="Outra ação", expected_version=4, actor_id="manager",
                                     correlation_id="corr-follow-up-conflict", strict_evidence=True)


def test_strict_duplicate_recurrence_remains_idempotent_after_evidence_retention_change():
    current = case(status="completed", version=1)
    linked = link_case_evidence(current, hypothesis_id="hyp-1",
                                evidence={"evidence_id": "duplicate-proof", "source_type": "text/csv",
                                          "source_ref": "upload/duplicate", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active"}, correlation_id="corr-link", actor_id="operator-1")
    recorded = record_case_recurrence(linked, recurrence_key="duplicate-strict", reason="Retorno",
                                      evidence_refs=["duplicate-proof"], expected_version=2,
                                      actor_id="operator-1", correlation_id="corr-record", strict_evidence=True)
    archived = {**recorded, "evidence_links": [{**recorded["evidence_links"][0], "status": "archived"}]}
    repeated = record_case_recurrence(archived, recurrence_key="duplicate-strict", reason="Retry",
                                      evidence_refs=["duplicate-proof"], expected_version=3,
                                      actor_id="operator-1", correlation_id="corr-retry", strict_evidence=True)
    assert repeated["deduplicated_recurrence"] is True and repeated["version"] == 3


def test_recurrence_follow_up_is_planned_idempotently_without_reopening_or_creating_task():
    current = case(status="completed", version=1)
    recorded = record_case_recurrence(current, recurrence_key="low-traffic", reason="Voltou",
                                      evidence_refs=["ev-recurrence"], expected_version=1, actor_id="operator-1",
                                      correlation_id="corr-recurrence")
    planned = prepare_recurrence_follow_up(recorded, recurrence_key="low-traffic", owner_id="operator-2",
                                           next_action="Revalidar readback", expected_version=2,
                                           actor_id="manager", correlation_id="corr-follow-up")
    follow_up = planned["recurrences"][0]["follow_up"]
    assert planned["version"] == 3 and planned["status"] == "completed"
    assert follow_up["status"] == "planned" and follow_up["case_reopened"] is False
    assert planned["events"][-1]["kind"] == "RecurrenceFollowUpPrepared"
    repeated = prepare_recurrence_follow_up(planned, recurrence_key="low-traffic", owner_id="other",
                                            next_action="Other", expected_version=3, actor_id="manager",
                                            correlation_id="corr-follow-up-2")
    assert repeated["deduplicated_follow_up"] is True and repeated["version"] == 3


def test_recurrence_follow_up_requires_existing_key_and_current_version():
    current = case(status="completed", version=1)
    with pytest.raises(CaseLifecycleError, match="recurrence_not_found"):
        prepare_recurrence_follow_up(current, recurrence_key="missing", owner_id="operator-2",
                                     next_action="Review", expected_version=1, actor_id="manager",
                                     correlation_id="corr")


def test_case_timeline_is_contextual_deterministic_and_paginated():
    current = case()
    current["events"] = [{"kind": "CaseCreated", "correlation_id": "c1"},
                          {"kind": "TaskCreated", "correlation_id": "c2"},
                          {"kind": "TaskTransitioned", "correlation_id": "c3"}]
    first = paginate_case_timeline(current, cursor=0, limit=2)
    assert first["total"] == 3 and first["next_cursor"] == 2
    assert [item["sequence"] for item in first["items"]] == [1, 2]
    second = paginate_case_timeline(current, cursor=first["next_cursor"], limit=2)
    assert second["next_cursor"] is None and second["items"][0]["kind"] == "TaskTransitioned"
    assert second["context"] == CONTEXT and second["external_mutation"] == "not_executed"


def test_case_timeline_validates_cursor_limit_events_and_context():
    with pytest.raises(CaseLifecycleError, match="timeline_cursor_invalid"):
        paginate_case_timeline(case(), cursor=-1)
    with pytest.raises(CaseLifecycleError, match="timeline_limit_invalid"):
        paginate_case_timeline(case(), limit=101)
    with pytest.raises(CaseLifecycleError, match="timeline_events_invalid"):
        paginate_case_timeline({**case(), "events": ["invalid"]})
    empty = paginate_case_timeline({**case(), "events": []})
    assert empty["missing_data"] == ["timeline_events"]


def test_strict_case_timeline_readback_validates_all_event_evidence_before_paging():
    current = case()
    current["events"] = [
        {"kind": "CaseCreated", "correlation_id": "c1", "evidence_refs": ["unknown"]},
        {"kind": "TaskVerificationRecorded", "correlation_id": "c2", "evidence_refs": []},
    ]
    with pytest.raises(CaseLifecycleError, match="evidence_not_linked"):
        paginate_case_timeline(current, cursor=1, limit=1, strict_evidence=True)

    linked = link_case_evidence(current, hypothesis_id="hyp-1",
                                evidence={"evidence_id": "timeline-proof", "source_type": "text/csv",
                                          "source_ref": "upload/timeline", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "validated"}, correlation_id="corr-link", actor_id="operator-1")
    linked["events"] = [
        {"kind": "CaseCreated", "correlation_id": "c1", "evidence_refs": ["timeline-proof"]},
        {"kind": "TaskVerificationRecorded", "correlation_id": "c2", "evidence_refs": []},
    ]
    page = paginate_case_timeline(linked, cursor=1, limit=1, strict_evidence=True)
    assert page["items"][0]["kind"] == "TaskVerificationRecorded"
    assert page["evidence_validation"] == "strict"

    archived = {**linked, "evidence_links": [{**linked["evidence_links"][0], "status": "archived"}]}
    with pytest.raises(CaseLifecycleError, match="evidence_not_usable"):
        paginate_case_timeline(archived, strict_evidence=True)


def test_dispatch_plan_exposes_ready_and_blocked_tasks_without_execution():
    planned = add_case_task(case(), task_id="task-a", title="A", assignee="ops", criterion="A", correlation_id="corr-a")
    planned = add_case_task(planned, task_id="task-b", title="B", assignee="ops", criterion="B",
                            depends_on=["task-a"], correlation_id="corr-b")
    plan = prepare_case_dispatch(planned, correlation_id="corr-dispatch")
    assert plan["status"] == "ready" and plan["dispatchable_task_ids"] == ["task-a"]
    assert plan["blocked_task_ids"] == ["task-b"]
    assert plan["authorization_required"] is True and plan["external_mutation"] == "not_executed"
    empty = prepare_case_dispatch({**case(), "tasks": []}, correlation_id="corr-empty")
    assert empty["status"] == "waiting_data" and empty["missing_data"] == ["tasks"]


def test_dispatch_plan_rejects_cycle_and_does_not_treat_in_progress_as_new_work():
    current = case(tasks=[{"task_id": "task-a", "status": "in_progress", "depends_on": []}], version=1)
    plan = prepare_case_dispatch(current, correlation_id="corr-dispatch")
    assert plan["status"] == "waiting_verification" and plan["dispatchable_task_ids"] == []
    cyclic = case(tasks=[{"task_id": "task-a", "status": "ready", "depends_on": ["task-b"]},
                         {"task_id": "task-b", "status": "ready", "depends_on": ["task-a"]}], version=1)
    with pytest.raises(CaseLifecycleError, match="dependency_cycle"):
        prepare_case_dispatch(cyclic, correlation_id="corr-cycle")


def test_dispatch_plan_distinguishes_waiting_verification_from_completed():
    waiting = case(tasks=[{"task_id": "task-a", "status": "in_progress", "depends_on": []}], version=1)
    assert prepare_case_dispatch(waiting, correlation_id="corr-wait")["status"] == "waiting_verification"
    complete = case(tasks=[{"task_id": "task-a", "status": "completed", "verified": True, "depends_on": []}], version=1)
    result = prepare_case_dispatch(complete, correlation_id="corr-complete")
    assert result["status"] == "completed" and result["dispatchable_task_ids"] == []


def test_dispatch_plan_requires_verified_readback_before_releasing_dependents():
    pending_readback = case(tasks=[
        {"task_id": "task-a", "status": "completed", "verified": False, "depends_on": []},
        {"task_id": "task-b", "status": "ready", "depends_on": ["task-a"]},
    ], version=1)
    plan = prepare_case_dispatch(pending_readback, correlation_id="corr-readback")
    assert plan["status"] == "blocked"
    assert plan["dispatchable_task_ids"] == []
    assert plan["blocked"][0]["reason"] == "dependency_verification_pending"
    assert plan["blocked"][0]["pending_verification"] == ["task-a"]

    only_pending_readback = case(tasks=[
        {"task_id": "task-a", "status": "completed", "verified": False, "depends_on": []},
    ], version=1)
    assert prepare_case_dispatch(only_pending_readback, correlation_id="corr-readback")["status"] == "waiting_verification"


def test_strict_dispatch_revalidates_task_readback_evidence_before_projection():
    malformed = case(tasks=[
        {"task_id": "task-a", "status": "completed", "verified": True, "depends_on": [],
         "completion_evidence_refs": ["unknown"], "verification_evidence_refs": ["unknown"]},
    ], version=1)
    with pytest.raises(CaseLifecycleError, match="evidence_not_linked"):
        prepare_case_dispatch(malformed, correlation_id="corr-strict", strict_evidence=True)

    no_readback = case(tasks=[
        {"task_id": "task-a", "status": "completed", "verified": True, "depends_on": []},
    ], version=1)
    with pytest.raises(CaseLifecycleError, match="verification_evidence_required"):
        prepare_case_dispatch(no_readback, correlation_id="corr-strict", strict_evidence=True)

    linked = link_case_evidence(case(), hypothesis_id="hyp-1",
                                evidence={"evidence_id": "dispatch-proof", "source_type": "text/csv",
                                          "source_ref": "upload/dispatch", "observed_at": "2026-12-09T10:00:00Z",
                                          "status": "active"}, correlation_id="corr-link", actor_id="operator-1")
    linked["tasks"] = [{"task_id": "task-a", "status": "completed", "verified": True, "depends_on": [],
                        "completion_evidence_refs": ["dispatch-proof"],
                        "verification_evidence_refs": ["dispatch-proof"]}]
    strict = prepare_case_dispatch(linked, correlation_id="corr-strict", strict_evidence=True)
    assert strict["status"] == "completed" and strict["evidence_validation"] == "strict"
