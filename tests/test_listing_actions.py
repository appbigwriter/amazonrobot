import pytest

from team_amazon.listing_actions import (ListingActionError, prepare_assisted_publication,
                                         reject_listing_proposal, request_listing_changes)
from team_amazon.listing_diff import prepare_listing_proposal


def proposal(**overrides):
    package = {
        "product_id": "p-1", "marketplace_id": "mkt-1", "base_version": "facts-v1", "rules_available": True,
        "fields": [{"name": "title", "value": "Novo", "claim_refs": ["ev-title"], "validation": "valid"}],
        "claims": [], "assets": [], "previous_fields": {"title": "Antigo"}, "approved_version": "facts-v1",
    }
    package.update(overrides.pop("package", {}))
    return prepare_listing_proposal(package, proposal_id="prop-1", expected_base_version="facts-v1", approval_ref="auth-1")


def test_request_changes_increments_revision_and_clears_approval():
    current = proposal()
    result = request_listing_changes(current, expected_revision=1, reviewer_id="reviewer-1",
                                     reasons=["Title needs source"], required_evidence=["ev-title-new"])
    assert result["status"] == "changes_requested" and result["revision"] == 2
    assert result["approval_ref"] is None
    assert result["change_reasons"] == ["Title needs source"]
    assert "ev-title-new" in result["missing_data"]


def test_request_changes_rejects_stale_revision():
    with pytest.raises(ListingActionError, match="proposal_revision_conflict"):
        request_listing_changes(proposal(), expected_revision=2, reviewer_id="reviewer-1", reasons=["Fix"])


def test_rejection_preserves_prior_history_and_reason():
    current = proposal()
    result = reject_listing_proposal(current, expected_revision=1, reviewer_id="reviewer-1", reason="Evidence conflict")
    assert result["status"] == "rejected" and result["revision"] == 2
    assert result["rejection_reason"] == "Evidence conflict"
    assert len(result["history"]) == 2
    assert result["external_publication"] == "not_executed"


def test_assisted_publication_requires_matching_authorization_and_context():
    current = proposal()
    handoff = prepare_assisted_publication(current, context={"marketplace_id": "mkt-1"}, actor_id="operator-1",
                                           authorization_ref="auth-1", correlation_id="cmd-1")
    assert handoff["status"] == "pending_external"
    assert handoff["mode"] == "assisted" and handoff["publication_status"] == "not_sent"
    assert handoff["verify_after"] is True


def test_assisted_publication_rejects_wrong_authorization_or_context():
    with pytest.raises(ListingActionError, match="approval_reference_mismatch"):
        prepare_assisted_publication(proposal(), context={"marketplace_id": "mkt-1"}, actor_id="operator-1",
                                     authorization_ref="wrong", correlation_id="cmd-1")
    with pytest.raises(ListingActionError, match="publication_context_mismatch"):
        prepare_assisted_publication(proposal(), context={"marketplace_id": "US"}, actor_id="operator-1",
                                     authorization_ref="auth-1", correlation_id="cmd-1")


def test_assisted_publication_rejects_changed_or_unapproved_proposal():
    changed = request_listing_changes(proposal(), expected_revision=1, reviewer_id="reviewer-1", reasons=["Fix"])
    with pytest.raises(ListingActionError, match="proposal_not_ready"):
        prepare_assisted_publication(changed, context={"marketplace_id": "mkt-1"}, actor_id="operator-1",
                                     authorization_ref="auth-1", correlation_id="cmd-1")
