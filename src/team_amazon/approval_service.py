"""Server-side approval and dispatch preconditions (SPEC-07/SPEC-20).

The HTTP layer may adapt this service, but it must not reproduce its checks.
All proposal reads and writes remain delegated to the context-bound repository.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Protocol

from .context import AccessContext, AuthorizationService
from .contracts import AuthorizationError, ConflictError, DomainError


def canonical_payload_hash(payload: Mapping[str, Any]) -> str:
    """Hash the exact JSON representation used for an approval decision."""
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ApprovalRepository(Protocol):
    def list_proposals(self, context: Any) -> list[dict[str, Any]]: ...
    def list_approvals(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]: ...
    def record_approval(self, context: Any, proposal_id: str, *, revision: int, payload: Mapping[str, Any], actor_id: str, decision: str, reason: str | None = None, idempotency_key: str | None = None) -> dict[str, Any]: ...
    def revoke_approval(self, context: Any, proposal_id: str, *, revision: int, actor_id: str, reason: str, idempotency_key: str | None = None) -> dict[str, Any]: ...


class ApprovalService:
    """Apply role, revision and approval-state checks at one backend seam."""

    def __init__(self, repository: ApprovalRepository, authorization: AuthorizationService | None = None) -> None:
        self.repository = repository
        self.authorization = authorization

    def _require_approver(self, context: Any, actor_id: str) -> None:
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("actor_required", "A decisão precisa identificar o aprovador.")
        if self.authorization is None:
            return
        if not isinstance(context, AccessContext):
            raise AuthorizationError("context_required_for_authorization")
        self.authorization.require(actor_id, "approve", context)

    def _proposal(self, context: Any, proposal_id: str, revision: int, payload_hash: str) -> dict[str, Any]:
        proposal = next((item for item in self.repository.list_proposals(context) if str(item.get("id")) == str(proposal_id)), None)
        if not proposal:
            raise DomainError("proposal_not_found", "Proposta não encontrada no contexto atual.")
        if proposal.get("revision") != revision or canonical_payload_hash(proposal.get("payload", {})) != payload_hash:
            raise ConflictError("O conteúdo ou a revisão mudou; reavalie a proposta atual.")
        return proposal

    def decide(self, context: Any, proposal_id: str, *, revision: int, payload_hash: str, actor_id: str, decision: str, reason: str | None = None, idempotency_key: str | None = None) -> dict[str, Any]:
        """Record one approval decision after all server-side checks."""
        self._require_approver(context, actor_id)
        if decision not in {"approved", "rejected", "changes_requested"}:
            raise DomainError("invalid_decision", "Decisão de aprovação inválida.")
        proposal = self._proposal(context, proposal_id, revision, payload_hash)
        return self.repository.record_approval(context, proposal_id, revision=revision, payload=proposal["payload"], actor_id=actor_id, decision=decision, reason=reason, idempotency_key=idempotency_key)

    def revoke(self, context: Any, proposal_id: str, *, revision: int, actor_id: str, reason: str, idempotency_key: str | None = None) -> dict[str, Any]:
        self._require_approver(context, actor_id)
        return self.repository.revoke_approval(context, proposal_id, revision=revision, actor_id=actor_id, reason=reason, idempotency_key=idempotency_key)

    def applicable_for_dispatch(self, context: Any, proposal_id: str, *, revision: int, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Return the approval only when the exact revision is still active."""
        expected_hash = canonical_payload_hash(payload)
        proposal = next((item for item in self.repository.list_proposals(context) if str(item.get("id")) == str(proposal_id)), None)
        if not proposal or proposal.get("revision") != revision or proposal.get("status") != "approved":
            raise ConflictError("Proposta não possui aprovação aplicável.")
        if canonical_payload_hash(proposal.get("payload", {})) != expected_hash:
            raise ConflictError("Payload de despacho diverge do conteúdo aprovado.")
        decisions = self.repository.list_approvals(context, proposal_id=proposal_id)
        if not decisions:
            raise ConflictError("Aprovação persistida não encontrada para a revisão.")
        latest = decisions[-1]
        if latest.get("revision") != revision or latest.get("payload_hash") != expected_hash or latest.get("decision") != "approved":
            raise ConflictError("Aprovação foi revogada ou está desatualizada.")
        return latest
