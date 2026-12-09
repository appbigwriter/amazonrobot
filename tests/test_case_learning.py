import pytest

from team_amazon.case_learning import CaseLearningError, consolidate_case_result


CASE = {"case_id": "case-1", "context": {"operation_id": "op-1", "account_id": "acct-1", "marketplace_id": "mkt-1"},
        "status": "completed", "version": 3}


def base(**overrides):
    value = {"case": CASE, "outcome_status": "confirmed", "outcome_summary": "Readback confirmou a correção",
             "evidence_refs": ["ev-final"], "limitations": [], "follow_up": {"owner": "operator-1", "next_review": "2026-12-16"},
             "learning": [{"statement": "Revalidar estoque antes de propor tráfego", "scope": "mkt-1", "evidence_refs": ["ev-final"]}],
             "expected_version": 3, "correlation_id": "corr-result"}
    value.update(overrides)
    return value


def test_confirmed_result_requires_completed_case_and_returns_evidence_backed_learning():
    result = consolidate_case_result(**base())
    assert result["status"] == "resolved" and result["result_known"] is True
    assert result["learning"][0]["evidence_refs"] == ["ev-final"]
    assert result["follow_up"]["required"] is True
    assert result["external_mutation"] == "not_executed"


def test_unknown_result_stays_inconclusive_and_does_not_emit_learning_claim():
    result = consolidate_case_result(**base(case={**CASE, "status": "verification"}, outcome_status="unknown",
                                              outcome_summary="Envio aceito, readback indisponível", learning=[]))
    assert result["status"] == "inconclusive" and result["result_known"] is False
    assert result["learning"] == []
    assert "resultado externo não confirmado" in result["limitations"]


def test_partial_result_with_learning_is_deferred_explicitly():
    result = consolidate_case_result(**base(case={**CASE, "status": "verification"}, outcome_status="partial",
                                             outcome_summary="Somente título aplicado"))
    assert result["status"] == "inconclusive"
    assert result["learning"] == []
    assert "aprendizado aguardando verificação do resultado" in result["limitations"]


def test_confirmed_result_rejects_missing_follow_up_or_unknown_learning_evidence():
    with pytest.raises(CaseLearningError, match="follow_up_required"):
        consolidate_case_result(**base(follow_up=None))
    with pytest.raises(CaseLearningError, match="learning_evidence_required"):
        consolidate_case_result(**base(learning=[{"statement": "Claim", "scope": "mkt-1", "evidence_refs": ["unknown"]}]))


def test_case_result_requires_version_and_scope():
    with pytest.raises(CaseLearningError, match="concurrent_update"):
        consolidate_case_result(**base(expected_version=2))
    with pytest.raises(CaseLearningError, match="marketplace_id_required"):
        consolidate_case_result(**base(case={"case_id": "case-1", "context": {"operation_id": "op-1", "account_id": "acct-1"}}))


def test_confirmed_learning_requires_all_case_tasks_verified():
    unverified = {**CASE, "tasks": [{"task_id": "task-1", "status": "completed", "verified": False}]}
    with pytest.raises(CaseLearningError, match="tasks_not_verified"):
        consolidate_case_result(**base(case=unverified))
    verified = {**CASE, "tasks": [{"task_id": "task-1", "status": "completed", "verified": True}]}
    result = consolidate_case_result(**base(case=verified))
    assert result["result_known"] is True


def test_learning_confidence_is_bounded_and_id_is_deterministic():
    first = consolidate_case_result(**base())
    second = consolidate_case_result(**base())
    assert len(first["learning"][0]["learning_id"]) == 64
    assert first["learning"][0]["learning_id"] == second["learning"][0]["learning_id"]
    with pytest.raises(CaseLearningError, match="learning_confidence_invalid"):
        consolidate_case_result(**base(learning=[{"statement": "Claim", "scope": "mkt-1",
                                                   "evidence_refs": ["ev-final"], "confidence": "certain"}]))


def test_strict_learning_requires_linked_usable_scoped_evidence():
    linked_case = {**CASE, "evidence_links": [{"evidence_id": "ev-final", "status": "active",
                                                 "operation_id": "op-1", "account_id": "acct-1",
                                                 "marketplace_id": "mkt-1"}]}
    result = consolidate_case_result(**base(case=linked_case, strict_evidence=True))
    assert result["result_known"] is True and result["evidence_validation"] == "strict"
    with pytest.raises(CaseLearningError, match="evidence_not_linked"):
        consolidate_case_result(**base(case=CASE, strict_evidence=True))
    archived = {**linked_case, "evidence_links": [{**linked_case["evidence_links"][0], "status": "archived"}]}
    with pytest.raises(CaseLearningError, match="evidence_not_usable"):
        consolidate_case_result(**base(case=archived, strict_evidence=True))
    malformed = {**linked_case, "evidence_links": [{**linked_case["evidence_links"][0], "status": "unknown"}]}
    with pytest.raises(CaseLearningError, match="evidence_status_invalid"):
        consolidate_case_result(**base(case=malformed, strict_evidence=True))
    with pytest.raises(CaseLearningError, match="evidence_scope_denied"):
        consolidate_case_result(**base(case={**linked_case, "evidence_links": [{**linked_case["evidence_links"][0],
                                                                                   "operation_id": "other"}]},
                                       strict_evidence=True))
