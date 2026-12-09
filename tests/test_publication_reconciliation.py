import pytest

from team_amazon.listing_actions import prepare_assisted_publication
from team_amazon.listing_diff import prepare_listing_proposal
from team_amazon.publication_reconciliation import PublicationReconciliationError, reconcile_publication


def handoff():
    package = {
        "product_id": "p-1", "marketplace_id": "mkt-1", "base_version": "facts-v1", "rules_available": True,
        "fields": [{"name": "title", "value": "Novo", "claim_refs": ["ev-title"], "validation": "valid"}],
        "claims": [], "assets": [], "previous_fields": {"title": "Antigo"}, "approved_version": "facts-v1",
    }
    proposal = prepare_listing_proposal(package, proposal_id="prop-1", expected_base_version="facts-v1", approval_ref="auth-1")
    return prepare_assisted_publication(proposal, context={"marketplace_id": "mkt-1"}, actor_id="operator-1",
                                       authorization_ref="auth-1", correlation_id="cmd-1")


def reconcile(**overrides):
    value = {"handoff": handoff(), "provider_status": "accepted", "observed": {"base_version": "facts-v1", "fields": {"title": "Novo"}},
             "observed_at": "2026-12-09T12:00:00Z", "idempotency_key": "idem-1", "attempt_id": "attempt-1"}
    value.update(overrides)
    return reconcile_publication(**value)


def test_provider_acceptance_requires_observed_confirmation():
    result = reconcile()
    assert result["status"] == "confirmed" and result["confirmation"] == "observed"
    assert result["next_action"] == "close_after_audit"
    assert result["external_mutation"] == "not_executed"


def test_accepted_without_readback_is_awaiting_confirmation_not_success():
    result = reconcile(observed=None)
    assert result["status"] == "awaiting_confirmation"
    assert result["confirmation"] == "unknown"
    assert result["next_action"] == "read_listing_again"


def test_timeout_and_unknown_never_retry_blindly():
    timeout = reconcile(provider_status="timeout", observed=None)
    assert timeout["status"] == "unknown"
    assert timeout["retry"] == "idempotency_reconcile_first"
    unknown = reconcile(provider_status="unknown", observed=None)
    assert unknown["status"] == "unknown"


def test_rejected_is_distinct_from_unconfirmed_timeout():
    result = reconcile(provider_status="rejected", observed=None)
    assert result["status"] == "rejected" and result["confirmation"] == "not_confirmed"


def test_partial_application_and_stale_base_are_explicit():
    partial = reconcile(observed={"base_version": "facts-v1", "fields": {"title": "Antigo"}})
    assert partial["status"] == "partial" and partial["missing_fields"] == ["title"]
    assert partial["pending_fields"] == ["title"] and partial["missing_evidence"] == ["title"]
    stale = reconcile(observed={"base_version": "facts-v2", "fields": {"title": "Novo"}})
    assert stale["status"] == "stale" and stale["next_action"] == "prepare_new_diff"
    assert stale["missing_data"] == ["base_version_revalidation"]


def test_partial_readback_preserves_field_evidence_and_confirmation_remains_pending():
    result = reconcile(observed={"base_version": "facts-v1", "fields": {"title": "Antigo"},
                                 "evidence_refs": ["readback-1"],
                                 "field_evidence": {"title": ["readback-title"]}})
    assert result["status"] == "partial" and result["confirmation"] == "not_confirmed"
    assert result["evidence_refs"] == ["readback-1"]
    assert result["field_evidence"] == {"title": ["readback-title"]}
    assert result["missing_evidence"] == []


def test_idempotency_key_deduplicates_without_new_attempt():
    previous = [{"attempt_id": "attempt-old", "idempotency_key": "idem-1", "status": "unknown"}]
    result = reconcile(previous_attempts=previous)
    assert result["status"] == "duplicate_attempt" and result["duplicate_of"] == "attempt-old"


@pytest.mark.parametrize("kwargs,code", [
    ({"provider_status": "sent"}, "provider_status_invalid"),
    ({"observed_at": "yesterday"}, "observed_at_invalid"),
    ({"observed": {"base_version": "facts-v1", "fields": {"title": "Antigo"},
                    "field_evidence": {"title": [""]}}}, "field_evidence_refs_invalid"),
])
def test_reconciliation_inputs_have_sanitized_codes(kwargs, code):
    with pytest.raises(PublicationReconciliationError, match=code):
        reconcile(**kwargs)
