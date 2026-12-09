import pytest

from team_amazon.listing_actions import (ListingActionError, approve_listing_proposal,
                                         prepare_assisted_publication, reject_listing_proposal,
                                         request_listing_changes)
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


def test_assisted_publication_rejects_cross_account_or_operation_proposal():
    current = proposal()
    current.update({"operation_id": "op-owner", "account_id": "seller-owner"})
    with pytest.raises(ListingActionError, match="publication_context_mismatch"):
        prepare_assisted_publication(current,
                                     context={"marketplace_id": "mkt-1", "operation_id": "op-other",
                                              "account_id": "seller-owner"},
                                     actor_id="operator-1", authorization_ref="auth-1", correlation_id="cmd-1")
    with pytest.raises(ListingActionError, match="publication_context_mismatch"):
        prepare_assisted_publication(current,
                                     context={"marketplace_id": "mkt-1", "operation_id": "op-owner",
                                              "account_id": "seller-other"},
                                     actor_id="operator-1", authorization_ref="auth-1", correlation_id="cmd-1")


def test_assisted_publication_rejects_changed_or_unapproved_proposal():
    changed = request_listing_changes(proposal(), expected_revision=1, reviewer_id="reviewer-1", reasons=["Fix"])
    with pytest.raises(ListingActionError, match="proposal_not_ready"):
        prepare_assisted_publication(changed, context={"marketplace_id": "mkt-1"}, actor_id="operator-1",
                                     authorization_ref="auth-1", correlation_id="cmd-1")


def test_approval_binds_handoff_to_material_payload_and_is_repeatable():
    current = proposal()
    approved = approve_listing_proposal(current, expected_revision=1, reviewer_id="reviewer-1",
                                        authorization_ref="auth-approved")
    assert approved["approval_status"] == "approved"
    assert approved["approved_revision"] == 1
    assert len(approved["approved_fingerprint"]) == 64
    again = approve_listing_proposal(approved, expected_revision=1, reviewer_id="reviewer-1",
                                     authorization_ref="auth-approved")
    assert again == approved
    handoff = prepare_assisted_publication(approved, context={"marketplace_id": "mkt-1"}, actor_id="operator-1",
                                           authorization_ref="auth-approved", correlation_id="cmd-approved")
    assert handoff["external_mutation"] == "not_executed"


def test_material_change_after_approval_invalidates_authorization():
    approved = approve_listing_proposal(proposal(), expected_revision=1, reviewer_id="reviewer-1",
                                        authorization_ref="auth-approved")
    tampered = dict(approved)
    tampered["changes"] = [dict(approved["changes"][0], to="Outro título")]
    with pytest.raises(ListingActionError, match="approval_invalidated"):
        prepare_assisted_publication(tampered, context={"marketplace_id": "mkt-1"}, actor_id="operator-1",
                                     authorization_ref="auth-approved", correlation_id="cmd-tampered")


def test_approval_rejects_stale_revision_or_missing_evidence():
    with pytest.raises(ListingActionError, match="proposal_revision_conflict"):
        approve_listing_proposal(proposal(), expected_revision=2, reviewer_id="reviewer-1",
                                 authorization_ref="auth-approved")
    no_evidence = proposal()
    no_evidence["status"] = "ready_for_review"
    no_evidence["missing_data"] = []
    no_evidence["changes"][0]["evidence_refs"] = []
    with pytest.raises(ListingActionError, match="publication_evidence_required"):
        approve_listing_proposal(no_evidence, expected_revision=1, reviewer_id="reviewer-1",
                                 authorization_ref="auth-approved")
