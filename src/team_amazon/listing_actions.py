"""Review and assisted-publication actions for versioned listing proposals."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import hashlib
import json
from typing import Any


class ListingActionError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ListingActionError(code)
    return value.strip()


def _revision(value: Any, code: str = "revision_invalid") -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ListingActionError(code)
    return value


def _proposal_fingerprint(proposal: Mapping[str, Any]) -> str:
    """Hash only the material review payload, excluding approval metadata."""
    payload = {
        "proposal_id": proposal.get("proposal_id"),
        "product_id": proposal.get("product_id"),
        "marketplace_id": proposal.get("marketplace_id"),
        "base_version": proposal.get("expected_base_version", proposal.get("base_version")),
        "changes": proposal.get("changes"),
    }
    try:
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        raise ListingActionError("proposal_payload_invalid") from None
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _advance(proposal: Mapping[str, Any], *, status: str, reviewer_id: str) -> dict[str, Any]:
    result = deepcopy(dict(proposal))
    current = _revision(result.get("revision"), "proposal_revision_invalid")
    result["revision"] = current + 1
    result["status"] = status
    result["approval_ref"] = None
    result["approval_status"] = None
    result["approved_revision"] = None
    result["approved_by"] = None
    result["approved_fingerprint"] = None
    result["reviewed_by"] = reviewer_id
    result["publication_status"] = "not_executed"
    result["external_publication"] = "not_executed"
    history = list(result.get("history", []))
    history.append({"revision": current + 1, "status": status})
    result["history"] = history
    return result


def approve_listing_proposal(proposal: Mapping[str, Any], *, expected_revision: int,
                             reviewer_id: str, authorization_ref: str) -> dict[str, Any]:
    """Record human approval bound to the exact material proposal payload.

    Approval is a local record only.  The proposal remains reviewable and the
    assisted handoff still has to re-check this fingerprint before any
    external executor is considered.
    """
    if not isinstance(proposal, Mapping):
        raise ListingActionError("proposal_required")
    expected_revision = _revision(expected_revision)
    current_revision = _revision(proposal.get("revision"), "proposal_revision_invalid")
    if current_revision != expected_revision:
        raise ListingActionError("proposal_revision_conflict")
    if proposal.get("status") != "ready_for_review":
        raise ListingActionError("proposal_not_reviewable")
    missing = proposal.get("missing_data", [])
    if not isinstance(missing, list):
        raise ListingActionError("proposal_missing_data_invalid")
    if missing:
        raise ListingActionError("proposal_missing_data")
    changes = proposal.get("changes")
    if not isinstance(changes, list) or not changes:
        raise ListingActionError("publication_changes_required")
    if any(not isinstance(item, Mapping) or not item.get("evidence_refs") for item in changes):
        raise ListingActionError("publication_evidence_required")
    reviewer_id = _text(reviewer_id, "reviewer_id_required")
    authorization_ref = _text(authorization_ref, "authorization_ref_required")
    fingerprint = _proposal_fingerprint(proposal)
    existing = proposal.get("approved_fingerprint")
    if existing is not None:
        if (proposal.get("approval_status") == "approved" and existing == fingerprint
                and proposal.get("approval_ref") == authorization_ref
                and proposal.get("approved_revision") == current_revision):
            return deepcopy(dict(proposal))
        raise ListingActionError("approval_conflict")
    result = deepcopy(dict(proposal))
    result.update({"approval_ref": authorization_ref, "approval_status": "approved",
                   "approved_revision": current_revision, "approved_by": reviewer_id,
                   "approved_fingerprint": fingerprint, "external_publication": "not_executed",
                   "publication_status": "not_executed"})
    result["approval_history"] = [*deepcopy(result.get("approval_history", [])),
                                   {"revision": current_revision, "authorization_ref": authorization_ref,
                                    "reviewer_id": reviewer_id, "fingerprint": fingerprint}]
    return result


def request_listing_changes(proposal: Mapping[str, Any], *, expected_revision: int,
                            reviewer_id: str, reasons: list[str], required_evidence: list[str] | None = None) -> dict[str, Any]:
    """Return a new review revision; approval never survives material changes."""
    if not isinstance(proposal, Mapping):
        raise ListingActionError("proposal_required")
    expected_revision = _revision(expected_revision)
    if _revision(proposal.get("revision"), "proposal_revision_invalid") != expected_revision:
        raise ListingActionError("proposal_revision_conflict")
    if proposal.get("status") not in {"ready_for_review", "waiting_data"}:
        raise ListingActionError("proposal_not_reviewable")
    reviewer_id = _text(reviewer_id, "reviewer_id_required")
    if not isinstance(reasons, list) or not reasons or any(not isinstance(reason, str) or not reason.strip() for reason in reasons):
        raise ListingActionError("change_reasons_required")
    evidence = required_evidence or []
    if not isinstance(evidence, list) or any(not isinstance(ref, str) or not ref.strip() for ref in evidence):
        raise ListingActionError("required_evidence_invalid")
    result = _advance(proposal, status="changes_requested", reviewer_id=reviewer_id)
    result["change_reasons"] = list(dict.fromkeys(reason.strip() for reason in reasons))
    result["required_evidence"] = list(dict.fromkeys(ref.strip() for ref in evidence))
    result["missing_data"] = list(dict.fromkeys([*result.get("missing_data", []), *result["required_evidence"]]))
    return result


def reject_listing_proposal(proposal: Mapping[str, Any], *, expected_revision: int,
                           reviewer_id: str, reason: str) -> dict[str, Any]:
    """Reject a proposal without deleting its evidence or prior history."""
    if not isinstance(proposal, Mapping):
        raise ListingActionError("proposal_required")
    if _revision(proposal.get("revision"), "proposal_revision_invalid") != _revision(expected_revision):
        raise ListingActionError("proposal_revision_conflict")
    if proposal.get("status") not in {"ready_for_review", "waiting_data", "changes_requested"}:
        raise ListingActionError("proposal_not_rejectable")
    reason = _text(reason, "rejection_reason_required")
    result = _advance(proposal, status="rejected", reviewer_id=_text(reviewer_id, "reviewer_id_required"))
    result["rejection_reason"] = reason
    return result


def prepare_assisted_publication(proposal: Mapping[str, Any], *, context: Mapping[str, Any],
                                 actor_id: str, authorization_ref: str,
                                 correlation_id: str) -> dict[str, Any]:
    """Prepare human-assisted handoff; this function never sends content."""
    if not isinstance(proposal, Mapping) or not isinstance(context, Mapping):
        raise ListingActionError("publication_inputs_required")
    if proposal.get("status") != "ready_for_review":
        raise ListingActionError("proposal_not_ready")
    authorization_ref = _text(authorization_ref, "authorization_ref_required")
    if proposal.get("approval_ref") != authorization_ref:
        raise ListingActionError("approval_reference_mismatch")
    if proposal.get("approval_status") == "approved":
        current_revision = _revision(proposal.get("revision"), "proposal_revision_invalid")
        if proposal.get("approved_revision") != current_revision:
            raise ListingActionError("approval_revision_stale")
        if proposal.get("approved_fingerprint") != _proposal_fingerprint(proposal):
            raise ListingActionError("approval_invalidated")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if proposal.get("product_id") is None or proposal.get("marketplace_id") != context.get("marketplace_id"):
        raise ListingActionError("publication_context_mismatch")
    for key in ("operation_id", "account_id"):
        if key in proposal and proposal.get(key) != context.get(key):
            raise ListingActionError("publication_context_mismatch")
    changes = proposal.get("changes")
    if not isinstance(changes, list) or not changes:
        raise ListingActionError("publication_changes_required")
    if any(not isinstance(item, Mapping) or not item.get("evidence_refs") for item in changes):
        raise ListingActionError("publication_evidence_required")
    return {"status": "pending_external", "mode": "assisted", "proposal_id": proposal.get("proposal_id"),
            "product_id": proposal.get("product_id"), "marketplace_id": proposal.get("marketplace_id"),
            "base_version": proposal.get("expected_base_version", proposal.get("base_version")),
            "actor_id": actor_id, "authorization_ref": authorization_ref, "correlation_id": correlation_id,
            "changes": deepcopy(changes), "verify_after": True, "publication_status": "not_sent",
            "external_mutation": "not_executed"}


__all__ = ["ListingActionError", "approve_listing_proposal", "request_listing_changes",
           "reject_listing_proposal", "prepare_assisted_publication"]
