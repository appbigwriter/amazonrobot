import pytest

from team_amazon.custom_proposals import (CustomProposalError, approve_custom_proposal,
                                          create_custom_proposal, prepare_custom_activation, revise_custom_proposal)


def flow(**overrides):
    value = {"status": "ready_for_review", "production_spec": {"text": "ok", "color": "red"},
             "rule_version": "custom-v1", "missing_data": []}
    value.update(overrides)
    return value


def make(**overrides):
    context = {"account_id": "acct-1", "marketplace_id": "mkt-1", "product_id": "p-1"}
    context.update(overrides.pop("context", {}))
    return create_custom_proposal(proposal_id="prop-1", context=context, flow_result=flow(**overrides), model_version="model-v1")


def test_create_proposal_is_versioned_and_persistence_ready_without_activation():
    result = make()
    assert result["revision"] == 1
    assert result["status"] == "ready_for_review"
    assert result["history"][0]["content_hash"] == result["content_hash"]
    assert result["activation_requested"] is False and result["external_mutation"] == "not_executed"


def test_pending_flow_can_be_saved_without_fabricating_production_spec():
    result = make(status="pending", production_spec=None, missing_data=["custom_costs"])
    assert result["status"] == "pending" and result["production_spec"] is None
    assert result["missing_data"] == ["custom_costs"]


def test_revision_requires_exact_revision_and_preserves_history():
    proposal = make()
    revised = revise_custom_proposal(proposal, expected_revision=1, production_spec={"text": "new", "color": "red"})
    assert revised["revision"] == 2
    assert len(revised["history"]) == 2
    assert revised["content_hash"] != proposal["content_hash"]
    with pytest.raises(CustomProposalError, match="proposal_revision_conflict"):
        revise_custom_proposal(proposal, expected_revision=2, production_spec={"text": "bad"})


def test_approval_requires_ready_revision_and_explicit_authorization():
    proposal = make()
    approved = approve_custom_proposal(proposal, expected_revision=1, actor_id="operator-1", authorization_ref="auth-1")
    assert approved["revision"] == 2 and approved["status"] == "approved"
    assert approved["approval"] == {"actor_id": "operator-1", "authorization_ref": "auth-1"}
    assert approved["activation_requested"] is False


def test_approved_proposal_cannot_be_revised_or_reapproved():
    approved = approve_custom_proposal(make(), expected_revision=1, actor_id="operator-1", authorization_ref="auth-1")
    with pytest.raises(CustomProposalError, match="approved_proposal_immutable"):
        revise_custom_proposal(approved, expected_revision=2, production_spec={"text": "again"})
    with pytest.raises(CustomProposalError, match="proposal_not_ready"):
        approve_custom_proposal(approved, expected_revision=2, actor_id="operator-1", authorization_ref="auth-2")


def test_pending_proposal_cannot_be_approved():
    with pytest.raises(CustomProposalError, match="proposal_not_ready"):
        approve_custom_proposal(make(status="pending", production_spec=None, missing_data=["custom_costs"]),
                                expected_revision=1, actor_id="operator-1", authorization_ref="auth-1")


def approved():
    return approve_custom_proposal(make(), expected_revision=1, actor_id="approver-1", authorization_ref="auth-1")


def test_activation_guard_revalidates_approved_context_and_versions_without_execution():
    result = prepare_custom_activation(approved(), context={"account_id": "acct-1", "marketplace_id": "mkt-1", "product_id": "p-1"},
                                       actor_id="operator-1", authorization_ref="auth-1", correlation_id="cmd-1",
                                       current_model_version="model-v1", current_rule_version="custom-v1")
    assert result["status"] == "pending_external"
    assert result["activation_status"] == "not_started" and result["activation_requested"] is False
    assert result["verify_after"] is True and result["external_mutation"] == "not_executed"


def test_activation_guard_blocks_stale_model_or_rule_before_handoff():
    model_stale = prepare_custom_activation(approved(), context={"account_id": "acct-1", "marketplace_id": "mkt-1", "product_id": "p-1"},
                                            actor_id="operator-1", authorization_ref="auth-1", correlation_id="cmd-1",
                                            current_model_version="model-v2", current_rule_version="custom-v1")
    assert model_stale["status"] == "stale" and model_stale["reason"] == "model_version_changed"
    rule_stale = prepare_custom_activation(approved(), context={"account_id": "acct-1", "marketplace_id": "mkt-1", "product_id": "p-1"},
                                           actor_id="operator-1", authorization_ref="auth-1", correlation_id="cmd-1",
                                           current_model_version="model-v1", current_rule_version="custom-v2")
    assert rule_stale["status"] == "stale" and rule_stale["reason"] == "rule_version_changed"


def test_activation_guard_rejects_wrong_context_or_authorization():
    with pytest.raises(CustomProposalError, match="authorization_reference_mismatch"):
        prepare_custom_activation(approved(), context={"account_id": "acct-1", "marketplace_id": "mkt-1", "product_id": "p-1"},
                                  actor_id="operator-1", authorization_ref="wrong", correlation_id="cmd-1",
                                  current_model_version="model-v1", current_rule_version="custom-v1")
    with pytest.raises(CustomProposalError, match="activation_context_mismatch"):
        prepare_custom_activation(approved(), context={"account_id": "other", "marketplace_id": "mkt-1", "product_id": "p-1"},
                                  actor_id="operator-1", authorization_ref="auth-1", correlation_id="cmd-1",
                                  current_model_version="model-v1", current_rule_version="custom-v1")


@pytest.mark.parametrize("kwargs,code", [
    ({"proposal_id": "", "context": {}, "flow_result": flow(), "model_version": "v1"}, "proposal_id_required"),
    ({"proposal_id": "p", "context": {"account_id": "a"}, "flow_result": flow(), "model_version": "v1"}, "marketplace_id_required"),
])
def test_proposal_shape_errors_are_stable(kwargs, code):
    with pytest.raises(CustomProposalError, match=code):
        create_custom_proposal(**kwargs)
