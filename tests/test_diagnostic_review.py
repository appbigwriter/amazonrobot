import pytest

from team_amazon.diagnostic_review import (DiagnosticReviewError, prepare_diagnostic_follow_up, prepare_review,
                                           resolve_contradiction, resolve_hypothesis)


CASE = {"case_id": "case-1", "context": {"operation_id": "op-1", "account_id": "acct-1", "marketplace_id": "mkt-1"}}


def review(**overrides):
    value = {
        "review_id": "review-1", "case": CASE, "objective": "Investigar baixa visitação",
        "facts": [{"fact_id": "fact-1", "name": "status", "value": "DISCOVERABLE",
                   "observed_at": "2026-12-09T10:00:00Z", "evidence_refs": ["ev-status"]}],
        "hypotheses": [{"hypothesis_id": "hyp-1", "text": "Oferta pode estar indisponível"},
                       {"hypothesis_id": "hyp-2", "text": "Tráfego pode estar ausente"}],
        "correlation_id": "corr-1",
    }
    value.update(overrides)
    return prepare_review(**value)


def test_prepare_review_separates_observed_facts_from_unresolved_hypotheses():
    result = review()
    assert result["status"] == "ready_for_review"
    assert result["facts"][0]["value"] == "DISCOVERABLE"
    assert all(item["classification"] == "hypothesis" for item in result["hypotheses"])
    assert result["evidence_refs"] == ["ev-status"]
    assert result["external_mutation"] == "not_executed"


def test_missing_fact_evidence_waits_without_inventing_value():
    result = review(facts=[{"fact_id": "fact-1", "name": "status", "value": None}])
    assert result["status"] == "waiting_data"
    assert "fact:fact-1:evidence" in result["missing_data"]
    assert result["facts"][0]["value"] is None


def test_resolve_requires_linked_evidence_and_expected_version():
    current = review()
    with pytest.raises(DiagnosticReviewError, match="evidence_not_linked"):
        resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                           explanation="Não há fonte", evidence_refs=["missing"], expected_version=1,
                           correlation_id="corr-resolve")
    resolved = resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                                  explanation="Readback sustenta a hipótese", evidence_refs=["ev-status"],
                                  expected_version=1, correlation_id="corr-resolve")
    assert resolved["status"] == "in_review" and resolved["version"] == 2
    assert resolved["hypotheses"][0]["classification"] == "confirmed"
    with pytest.raises(DiagnosticReviewError, match="concurrent_update"):
        resolve_hypothesis(resolved, hypothesis_id="hyp-2", classification="discarded",
                           explanation="Descartada", evidence_refs=[], expected_version=1,
                           correlation_id="corr-stale")


def test_strict_hypothesis_resolution_is_idempotent_and_rejects_payload_conflicts():
    current = review()
    resolved = resolve_hypothesis(current, hypothesis_id="hyp-1", classification="discarded",
                                  explanation="Sem suporte", evidence_refs=["ev-status"],
                                  expected_version=1, correlation_id="corr-resolve", strict_payload=True)
    repeated = resolve_hypothesis(resolved, hypothesis_id="hyp-1", classification="discarded",
                                  explanation="Sem suporte", evidence_refs=["ev-status"],
                                  expected_version=2, correlation_id="corr-retry", strict_payload=True)
    assert repeated["hypothesis_resolution_deduplicated"] is True
    assert repeated["version"] == 2 and repeated["hypothesis_resolution_validation"] == "strict"
    with pytest.raises(DiagnosticReviewError, match="hypothesis_payload_conflict"):
        resolve_hypothesis(resolved, hypothesis_id="hyp-1", classification="inconclusive",
                           explanation="Dados insuficientes", evidence_refs=[], expected_version=2,
                           correlation_id="corr-conflict", strict_payload=True)
    with pytest.raises(DiagnosticReviewError, match="strict_payload_invalid"):
        resolve_hypothesis(current, hypothesis_id="hyp-1", classification="discarded",
                           explanation="Sem suporte", evidence_refs=["ev-status"], expected_version=1,
                           correlation_id="corr-invalid", strict_payload="yes")


def test_all_hypotheses_discarded_or_inconclusive_close_review_status_without_claiming_sales():
    current = review()
    discarded = resolve_hypothesis(current, hypothesis_id="hyp-1", classification="discarded",
                                    explanation="Sem suporte no período", evidence_refs=["ev-status"],
                                    expected_version=1, correlation_id="corr-1")
    final = resolve_hypothesis(discarded, hypothesis_id="hyp-2", classification="inconclusive",
                               explanation="Dados insuficientes para distinguir tráfego", evidence_refs=[],
                               expected_version=2, correlation_id="corr-2")
    assert final["status"] == "inconclusive"
    assert not any("sales" in str(item).lower() for item in final["facts"])
    assert final["events"][-1]["kind"] == "HypothesisResolved"


def test_contradictory_facts_wait_and_confirmation_is_blocked_until_explicit_resolution():
    current = review(facts=[
        {"fact_id": "fact-1", "name": "status", "value": "DISCOVERABLE", "evidence_refs": ["ev-status"]},
        {"fact_id": "fact-2", "name": "status", "value": "NOT_BUYABLE", "evidence_refs": ["ev-status"]},
    ])
    assert current["status"] == "waiting_data"
    assert current["conflicts"][0]["fact_ids"] == ["fact-1", "fact-2"]
    with pytest.raises(DiagnosticReviewError, match="fact_conflict_unresolved"):
        resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed", explanation="Confirm",
                           evidence_refs=["ev-status"], expected_version=1, correlation_id="corr-confirm")
    resolved = resolve_contradiction(current, field="status", selected_fact_id="fact-1",
                                     rationale="Fonte mais recente no mesmo período", evidence_refs=["ev-status"],
                                     expected_version=1, correlation_id="corr-conflict")
    assert resolved["conflicts"][0]["status"] == "resolved"
    assert resolved["facts"][0]["value"] == "DISCOVERABLE" and resolved["facts"][1]["value"] == "NOT_BUYABLE"
    assert "fact_conflict:status" not in resolved["missing_data"]
    assert resolved["events"][-1]["kind"] == "ContradictionResolved"


def test_contradiction_resolution_requires_known_fact_and_evidence():
    current = review(facts=[
        {"fact_id": "fact-1", "name": "status", "value": "A", "evidence_refs": ["ev-status"]},
        {"fact_id": "fact-2", "name": "status", "value": "B", "evidence_refs": ["ev-status"]},
    ])
    with pytest.raises(DiagnosticReviewError, match="contradiction_evidence_required"):
        resolve_contradiction(current, field="status", selected_fact_id="fact-1", rationale="x", evidence_refs=[],
                              expected_version=1, correlation_id="corr")
    with pytest.raises(DiagnosticReviewError, match="selected_fact_not_in_conflict"):
        resolve_contradiction(current, field="status", selected_fact_id="fact-3", rationale="x",
                              evidence_refs=["ev-status"], expected_version=1, correlation_id="corr")


def test_strict_contradiction_resolution_is_idempotent_and_rejects_payload_conflicts():
    current = review(facts=[
        {"fact_id": "fact-1", "name": "status", "value": "A", "evidence_refs": ["ev-status"]},
        {"fact_id": "fact-2", "name": "status", "value": "B", "evidence_refs": ["ev-status"]},
    ])
    resolved = resolve_contradiction(current, field="status", selected_fact_id="fact-1",
                                     rationale="Fonte mais recente", evidence_refs=["ev-status"],
                                     expected_version=1, correlation_id="corr-conflict", strict_payload=True)
    repeated = resolve_contradiction(resolved, field="status", selected_fact_id="fact-1",
                                     rationale="Fonte mais recente", evidence_refs=["ev-status"],
                                     expected_version=2, correlation_id="corr-retry", strict_payload=True)
    assert repeated["contradiction_resolution_deduplicated"] is True
    assert repeated["version"] == 2 and repeated["contradiction_resolution_validation"] == "strict"
    with pytest.raises(DiagnosticReviewError, match="contradiction_payload_conflict"):
        resolve_contradiction(resolved, field="status", selected_fact_id="fact-1",
                              rationale="Outra fonte", evidence_refs=["ev-status"], expected_version=2,
                              correlation_id="corr-conflict-2", strict_payload=True)
    with pytest.raises(DiagnosticReviewError, match="strict_payload_invalid"):
        resolve_contradiction(current, field="status", selected_fact_id="fact-1",
                              rationale="Fonte mais recente", evidence_refs=["ev-status"], expected_version=1,
                              correlation_id="corr-invalid", strict_payload="yes")


def test_strict_hypothesis_resolution_requires_readback_status_and_marks_mode():
    current = review()
    with pytest.raises(DiagnosticReviewError, match="evidence_status_unknown"):
        resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                           explanation="Readback ausente", evidence_refs=["ev-status"],
                           expected_version=1, correlation_id="corr-strict", strict_evidence=True)

    current = review(evidence_records={"ev-status": {"status": "archived"}})
    with pytest.raises(DiagnosticReviewError, match="evidence_not_usable"):
        resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                           explanation="Fonte arquivada", evidence_refs=["ev-status"],
                           expected_version=1, correlation_id="corr-strict", strict_evidence=True)

    current = review(evidence_records={
        "ev-status": {"status": "validated", "context": CASE["context"]},
    })
    resolved = resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                                  explanation="Readback verificável", evidence_refs=["ev-status"],
                                  expected_version=1, correlation_id="corr-strict", strict_evidence=True)
    assert resolved["evidence_validation"] == "strict"


def test_prepare_review_preserves_hypothesis_evidence_for_strict_resolution():
    current = review(
        hypotheses=[{"hypothesis_id": "hyp-1", "text": "Oferta indisponível",
                     "evidence_refs": ["ev-hyp"]},
                     {"hypothesis_id": "hyp-2", "text": "Tráfego ausente"}],
        evidence_records={"ev-hyp": {"status": "validated", "context": CASE["context"]}},
    )
    assert current["hypotheses"][0]["evidence_refs"] == ["ev-hyp"]
    assert "ev-hyp" in current["evidence_refs"]
    resolved = resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                                  explanation="Readback ligado à hipótese", evidence_refs=["ev-hyp"],
                                  expected_version=1, correlation_id="corr-strict", strict_evidence=True)
    assert resolved["evidence_validation"] == "strict"


def test_strict_resolution_rejects_mismatched_evidence_record_identity():
    current = review(evidence_records={
        "ev-status": {"evidence_id": "different-ref", "status": "validated", "context": CASE["context"]},
    })
    with pytest.raises(DiagnosticReviewError, match="evidence_record_mismatch"):
        resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                           explanation="Identidade divergente", evidence_refs=["ev-status"],
                           expected_version=1, correlation_id="corr-strict", strict_evidence=True)


def test_strict_review_preparation_validates_readback_before_ready_state():
    with pytest.raises(DiagnosticReviewError, match="evidence_status_unknown"):
        review(strict_evidence=True)
    with pytest.raises(DiagnosticReviewError, match="evidence_not_usable"):
        review(strict_evidence=True, evidence_records={"ev-status": {"status": "archived"}})
    prepared = review(strict_evidence=True, evidence_records={
        "ev-status": {"evidence_id": "ev-status", "status": "validated", "context": CASE["context"]},
    })
    assert prepared["status"] == "ready_for_review"
    assert prepared["evidence_validation"] == "strict"


def test_strict_resolution_rejects_readback_not_attached_to_review_fact():
    current = review(evidence_records={
        "ev-status": {"status": "validated", "context": CASE["context"]},
        "ev-extra": {"status": "validated", "context": CASE["context"]},
    })
    current["evidence_refs"].append("ev-extra")
    with pytest.raises(DiagnosticReviewError, match="evidence_not_linked"):
        resolve_hypothesis(current, hypothesis_id="hyp-1", classification="confirmed",
                           explanation="Agregado adulterado", evidence_refs=["ev-extra"],
                           expected_version=1, correlation_id="corr-strict", strict_evidence=True)


def test_strict_contradiction_resolution_rejects_foreign_readback_scope():
    current = review(evidence_records={
        "ev-status": {"status": "active", "context": {**CASE["context"], "account_id": "other"}},
    })
    with pytest.raises(DiagnosticReviewError, match="evidence_scope_denied"):
        resolve_contradiction(
            review(facts=[
                {"fact_id": "fact-1", "name": "status", "value": "A", "evidence_refs": ["ev-status"]},
                {"fact_id": "fact-2", "name": "status", "value": "B", "evidence_refs": ["ev-status"]},
            ], evidence_records=current["evidence_records"]),
            field="status", selected_fact_id="fact-1", rationale="Escopo inválido",
            evidence_refs=["ev-status"], expected_version=1, correlation_id="corr-strict",
            strict_evidence=True,
        )


def test_strict_contradiction_requires_evidence_on_the_conflicting_facts():
    current = review(facts=[
        {"fact_id": "fact-1", "name": "status", "value": "A", "evidence_refs": ["ev-status"]},
        {"fact_id": "fact-2", "name": "status", "value": "B", "evidence_refs": ["ev-status"]},
        {"fact_id": "fact-price", "name": "price", "value": 10, "evidence_refs": ["ev-price"]},
    ], evidence_records={
        "ev-status": {"status": "validated", "context": CASE["context"]},
        "ev-price": {"status": "validated", "context": CASE["context"]},
    })
    with pytest.raises(DiagnosticReviewError, match="evidence_not_linked"):
        resolve_contradiction(current, field="status", selected_fact_id="fact-1",
                              rationale="Fonte não sustenta o conflito", evidence_refs=["ev-price"],
                              expected_version=1, correlation_id="corr-strict", strict_evidence=True)


def test_diagnostic_strict_evidence_flag_is_boolean():
    with pytest.raises(DiagnosticReviewError, match="strict_evidence_invalid"):
        resolve_hypothesis(review(), hypothesis_id="hyp-1", classification="discarded",
                           explanation="Modo inválido", evidence_refs=[], expected_version=1,
                           correlation_id="corr-strict", strict_evidence="yes")


def test_inconclusive_review_gets_idempotent_follow_up_without_resolution_claim():
    current = review(facts=[])
    planned = prepare_diagnostic_follow_up(current, follow_up_key="missing-facts", owner_id="operator-1",
                                            next_action="Solicitar relatório do período", questions=["Qual fonte cobre o período?"],
                                            expected_version=1, correlation_id="corr-follow-up")
    assert planned["status"] == "waiting_data" and planned["version"] == 2
    assert planned["follow_up"]["review_resolved"] is False
    assert planned["events"][-1]["kind"] == "DiagnosticFollowUpPrepared"
    repeated = prepare_diagnostic_follow_up(planned, follow_up_key="missing-facts", owner_id="other",
                                             next_action="Other", questions=["Other"], expected_version=2,
                                             correlation_id="corr-follow-up-2")
    assert repeated["deduplicated_follow_up"] is True and repeated["version"] == 2


def test_strict_follow_up_idempotency_rejects_payload_conflict():
    planned = prepare_diagnostic_follow_up(
        review(facts=[]), follow_up_key="strict-missing", owner_id="operator-1",
        next_action="Solicitar relatório", questions=["Qual período?"], expected_version=1,
        correlation_id="corr-follow-up", strict_payload=True,
    )
    repeated = prepare_diagnostic_follow_up(
        planned, follow_up_key="strict-missing", owner_id="operator-1",
        next_action="Solicitar relatório", questions=["Qual período?"], expected_version=2,
        correlation_id="corr-follow-up-retry", strict_payload=True,
    )
    assert repeated["deduplicated_follow_up"] is True
    assert repeated["follow_up_validation"] == "strict"
    with pytest.raises(DiagnosticReviewError, match="follow_up_payload_conflict"):
        prepare_diagnostic_follow_up(
            planned, follow_up_key="strict-missing", owner_id="other",
            next_action="Outra ação", questions=["Outra pergunta"], expected_version=2,
            correlation_id="corr-follow-up-conflict", strict_payload=True,
        )
    with pytest.raises(DiagnosticReviewError, match="strict_payload_invalid"):
        prepare_diagnostic_follow_up(
            review(facts=[]), follow_up_key="bad", owner_id="operator-1",
            next_action="Solicitar", questions=["Qual?"], expected_version=1,
            correlation_id="corr-follow-up", strict_payload="yes",
        )


def test_follow_up_requires_questions_current_version_and_unresolved_review():
    current = review()
    with pytest.raises(DiagnosticReviewError, match="follow_up_questions_required"):
        prepare_diagnostic_follow_up(current, follow_up_key="x", owner_id="operator-1", next_action="Ask",
                                     questions=[], expected_version=1, correlation_id="corr")
    with pytest.raises(DiagnosticReviewError, match="concurrent_update"):
        prepare_diagnostic_follow_up(current, follow_up_key="x", owner_id="operator-1", next_action="Ask",
                                     questions=["Question"], expected_version=2, correlation_id="corr")
    resolved = resolve_hypothesis(current, hypothesis_id="hyp-1", classification="discarded",
                                  explanation="Sem suporte", evidence_refs=["ev-status"], expected_version=1,
                                  correlation_id="corr-resolve")
    resolved = resolve_hypothesis(resolved, hypothesis_id="hyp-2", classification="discarded",
                                  explanation="Sem suporte", evidence_refs=["ev-status"], expected_version=2,
                                  correlation_id="corr-resolve-2")
    with pytest.raises(DiagnosticReviewError, match="review_already_resolved"):
        prepare_diagnostic_follow_up(resolved, follow_up_key="x", owner_id="operator-1", next_action="Ask",
                                     questions=["Question"], expected_version=3, correlation_id="corr")


def test_diagnostic_mutations_fail_closed_when_review_context_is_incomplete():
    malformed = {**review(), "context": {"operation_id": "op-1", "account_id": "acct-1"}}
    with pytest.raises(DiagnosticReviewError, match="marketplace_id_required"):
        resolve_hypothesis(malformed, hypothesis_id="hyp-1", classification="discarded", explanation="x",
                           evidence_refs=[], expected_version=1, correlation_id="corr")


def test_invalid_context_or_duplicate_hypothesis_is_rejected():
    with pytest.raises(DiagnosticReviewError, match="marketplace_id_required"):
        prepare_review(review_id="r", case={"case_id": "c", "context": {"operation_id": "o", "account_id": "a"}},
                       objective="x", facts=[], hypotheses=["h"], correlation_id="corr")
    with pytest.raises(DiagnosticReviewError, match="hypothesis_id_required"):
        resolve_hypothesis(review(), hypothesis_id="", classification="discarded", explanation="x", evidence_refs=[],
                           expected_version=1, correlation_id="corr")
    with pytest.raises(DiagnosticReviewError, match="hypothesis_id_duplicate"):
        prepare_review(
            review_id="duplicate", case=CASE, objective="x", facts=[],
            hypotheses=[{"hypothesis_id": "same", "text": "A"},
                        {"hypothesis_id": "same", "text": "B"}], correlation_id="corr",
        )
