import pytest

from team_amazon.diagnostic_review import DiagnosticReviewError, prepare_review, resolve_hypothesis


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


def test_invalid_context_or_duplicate_hypothesis_is_rejected():
    with pytest.raises(DiagnosticReviewError, match="marketplace_id_required"):
        prepare_review(review_id="r", case={"case_id": "c", "context": {"operation_id": "o", "account_id": "a"}},
                       objective="x", facts=[], hypotheses=["h"], correlation_id="corr")
    with pytest.raises(DiagnosticReviewError, match="hypothesis_id_required"):
        resolve_hypothesis(review(), hypothesis_id="", classification="discarded", explanation="x", evidence_refs=[],
                           expected_version=1, correlation_id="corr")
