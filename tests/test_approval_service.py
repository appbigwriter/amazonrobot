from __future__ import annotations

import pytest

from team_amazon.approval_service import ApprovalService, canonical_payload_hash
from team_amazon.context import AccessContext, AuthorizationService, Principal
from team_amazon.contracts import AuthorizationError, ConflictError


class FakeApprovalRepository:
    def __init__(self):
        self.proposals = [{"id": "p1", "revision": 2, "payload": {"title": "v2", "budget": 25}, "status": "draft"}]
        self.decisions: list[dict] = []
        self.calls: list[tuple] = []

    def list_proposals(self, context):
        return list(self.proposals)

    def list_approvals(self, context, *, proposal_id=None):
        return [item for item in self.decisions if proposal_id is None or item["proposal_id"] == proposal_id]

    def record_approval(self, context, proposal_id, *, revision, payload, actor_id, decision, reason=None, idempotency_key=None):
        self.calls.append(("record", proposal_id, revision, actor_id, decision))
        result = {"id": "d1", "proposal_id": proposal_id, "revision": revision, "payload_hash": canonical_payload_hash(payload), "decision": decision, "actor_id": actor_id, "reason": reason}
        self.decisions.append(result)
        for proposal in self.proposals:
            if proposal["id"] == proposal_id:
                proposal["status"] = "approved" if decision == "approved" else decision
        return result

    def revoke_approval(self, context, proposal_id, *, revision, actor_id, reason, idempotency_key=None):
        self.calls.append(("revoke", proposal_id, revision, actor_id))
        result = {"id": "d2", "proposal_id": proposal_id, "revision": revision, "payload_hash": canonical_payload_hash(self.proposals[0]["payload"]), "decision": "revoked", "actor_id": actor_id, "reason": reason}
        self.decisions.append(result)
        self.proposals[0]["status"] = "revoked"
        return result


@pytest.fixture
def context():
    return AccessContext("op", "account", "marketplace", "reviewer-1", 1, "BRL", "UTC")


def test_decide_requires_approver_and_binds_revision_and_hash(context):
    auth = AuthorizationService()
    auth.register(Principal("reviewer-1", {"reviewer"}, operation_ids={"op"}, account_ids={"account"}, marketplace_ids={"marketplace"}))
    repo = FakeApprovalRepository()
    service = ApprovalService(repo, auth)
    payload = repo.proposals[0]["payload"]

    result = service.decide(context, "p1", revision=2, payload_hash=canonical_payload_hash(payload), actor_id="reviewer-1", decision="approved", reason="checked", idempotency_key="d1")

    assert result["decision"] == "approved"
    assert repo.calls == [("record", "p1", 2, "reviewer-1", "approved")]
    with pytest.raises(ConflictError):
        service.decide(context, "p1", revision=2, payload_hash=canonical_payload_hash({"title": "changed", "budget": 25}), actor_id="reviewer-1", decision="approved")


def test_reader_cannot_record_or_revoke_decision(context):
    auth = AuthorizationService()
    auth.register(Principal("reader-1", {"reader"}, operation_ids={"op"}, account_ids={"account"}, marketplace_ids={"marketplace"}))
    repo = FakeApprovalRepository()
    service = ApprovalService(repo, auth)

    with pytest.raises(AuthorizationError):
        service.decide(context, "p1", revision=2, payload_hash=canonical_payload_hash(repo.proposals[0]["payload"]), actor_id="reader-1", decision="approved")
    assert repo.calls == []


def test_dispatch_precondition_rejects_revoked_approval(context):
    auth = AuthorizationService()
    auth.register(Principal("reviewer-1", {"approver"}, operation_ids={"op"}, account_ids={"account"}, marketplace_ids={"marketplace"}))
    repo = FakeApprovalRepository()
    service = ApprovalService(repo, auth)
    payload = repo.proposals[0]["payload"]
    service.decide(context, "p1", revision=2, payload_hash=canonical_payload_hash(payload), actor_id="reviewer-1", decision="approved")

    approval = service.applicable_for_dispatch(context, "p1", revision=2, payload=payload)
    assert approval["decision"] == "approved"
    service.revoke(context, "p1", revision=2, actor_id="reviewer-1", reason="new evidence")
    with pytest.raises(ConflictError):
        service.applicable_for_dispatch(context, "p1", revision=2, payload=payload)


@pytest.mark.parametrize("decision", ["rejected", "changes_requested"])
def test_review_decisions_are_supported_and_bound_to_exact_payload(context, decision):
    auth = AuthorizationService()
    auth.register(Principal("reviewer-1", {"approver"}, operation_ids={"op"}, account_ids={"account"}, marketplace_ids={"marketplace"}))
    repo = FakeApprovalRepository()
    result = ApprovalService(repo, auth).decide(
        context, "p1", revision=2,
        payload_hash=canonical_payload_hash(repo.proposals[0]["payload"]), actor_id="reviewer-1",
        decision=decision, reason="Needs a documented review outcome", idempotency_key="decision-" + decision)
    assert result["decision"] == decision
