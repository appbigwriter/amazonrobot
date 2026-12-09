"""Versioned Amazon Custom proposal contract for persistence integration.

This is deliberately a pure command/record layer.  The root persistence
adapter owns database storage; this module provides stable optimistic-revision
semantics and never enrolls, activates, or dispatches production work.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import hashlib
import json
from typing import Any


class CustomProposalError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CustomProposalError(code)
    return value.strip()


def _hash(record: Mapping[str, Any]) -> str:
    payload = {key: value for key, value in record.items() if key not in {"history", "content_hash"}}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _revision(value: Any, code: str = "expected_revision_invalid") -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise CustomProposalError(code)
    return value


def create_custom_proposal(*, proposal_id: str, context: Mapping[str, Any], flow_result: Mapping[str, Any],
                           model_version: str) -> dict[str, Any]:
    """Create a persistence-ready immutable revision from a validated flow."""
    proposal_id = _text(proposal_id, "proposal_id_required")
    model_version = _text(model_version, "model_version_required")
    if not isinstance(context, Mapping) or not isinstance(flow_result, Mapping):
        raise CustomProposalError("proposal_inputs_required")
    account_id = _text(context.get("account_id"), "account_id_required")
    marketplace_id = _text(context.get("marketplace_id"), "marketplace_id_required")
    product_id = _text(context.get("product_id"), "product_id_required")
    status = flow_result.get("status")
    if status not in {"ready_for_review", "pending"}:
        raise CustomProposalError("flow_not_proposable")
    production_spec = flow_result.get("production_spec")
    if status == "ready_for_review" and not isinstance(production_spec, Mapping):
        raise CustomProposalError("production_spec_required")
    record = {"proposal_id": proposal_id, "account_id": account_id, "marketplace_id": marketplace_id,
              "product_id": product_id, "model_version": model_version, "status": status,
              "production_spec": deepcopy(dict(production_spec)) if isinstance(production_spec, Mapping) else None,
              "rule_version": flow_result.get("rule_version"), "missing_data": list(flow_result.get("missing_data", [])),
              "revision": 1, "approval": None, "activation_requested": False,
              "external_mutation": "not_executed"}
    record["content_hash"] = _hash(record)
    record["history"] = [{"revision": 1, "status": status, "content_hash": record["content_hash"]}]
    return record


def revise_custom_proposal(proposal: Mapping[str, Any], *, expected_revision: int,
                           production_spec: Mapping[str, Any] | None = None,
                           rule_version: str | None = None) -> dict[str, Any]:
    """Apply a draft change only against the caller's exact revision."""
    if not isinstance(proposal, Mapping):
        raise CustomProposalError("proposal_required")
    expected_revision = _revision(expected_revision)
    current = _revision(proposal.get("revision"), "proposal_revision_invalid")
    if current != expected_revision:
        raise CustomProposalError("proposal_revision_conflict")
    if proposal.get("status") == "approved":
        raise CustomProposalError("approved_proposal_immutable")
    if production_spec is not None and not isinstance(production_spec, Mapping):
        raise CustomProposalError("production_spec_invalid")
    result = deepcopy(dict(proposal))
    result["production_spec"] = deepcopy(dict(production_spec)) if production_spec is not None else result.get("production_spec")
    if rule_version is not None:
        result["rule_version"] = _text(rule_version, "rule_version_invalid")
    result["revision"] = current + 1
    result["status"] = "ready_for_review" if result.get("production_spec") is not None else "pending"
    result["approval"] = None
    result["activation_requested"] = False
    result["external_mutation"] = "not_executed"
    result["content_hash"] = _hash(result)
    history = list(result.get("history", []))
    history.append({"revision": result["revision"], "status": result["status"], "content_hash": result["content_hash"]})
    result["history"] = history
    return result


def approve_custom_proposal(proposal: Mapping[str, Any], *, expected_revision: int,
                            actor_id: str, authorization_ref: str) -> dict[str, Any]:
    """Approve a reviewable proposal; approval is not activation or enrollment."""
    if not isinstance(proposal, Mapping):
        raise CustomProposalError("proposal_required")
    expected_revision = _revision(expected_revision)
    if _revision(proposal.get("revision"), "proposal_revision_invalid") != expected_revision:
        raise CustomProposalError("proposal_revision_conflict")
    if proposal.get("status") != "ready_for_review":
        raise CustomProposalError("proposal_not_ready")
    actor_id = _text(actor_id, "actor_id_required")
    authorization_ref = _text(authorization_ref, "authorization_ref_required")
    result = deepcopy(dict(proposal))
    result["revision"] = expected_revision + 1
    result["status"] = "approved"
    result["approval"] = {"actor_id": actor_id, "authorization_ref": authorization_ref}
    result["activation_requested"] = False
    result["external_mutation"] = "not_executed"
    result["content_hash"] = _hash(result)
    history = list(result.get("history", []))
    history.append({"revision": result["revision"], "status": "approved", "content_hash": result["content_hash"]})
    result["history"] = history
    return result


def prepare_custom_activation(proposal: Mapping[str, Any], *, context: Mapping[str, Any],
                              actor_id: str, authorization_ref: str, correlation_id: str,
                              current_model_version: str, current_rule_version: str | None) -> dict[str, Any]:
    """Prepare activation handoff only after revalidating the approved revision."""
    if not isinstance(proposal, Mapping) or not isinstance(context, Mapping):
        raise CustomProposalError("activation_inputs_required")
    if proposal.get("status") != "approved":
        raise CustomProposalError("proposal_not_approved")
    actor_id = _text(actor_id, "actor_id_required")
    authorization_ref = _text(authorization_ref, "authorization_ref_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if proposal.get("approval", {}).get("authorization_ref") != authorization_ref:
        raise CustomProposalError("authorization_reference_mismatch")
    for key in ("account_id", "marketplace_id", "product_id"):
        if proposal.get(key) != context.get(key):
            raise CustomProposalError("activation_context_mismatch")
    if _text(current_model_version, "current_model_version_required") != proposal.get("model_version"):
        return {"status": "stale", "reason": "model_version_changed", "proposal_id": proposal.get("proposal_id"),
                "activation_requested": False, "external_mutation": "not_executed"}
    proposal_rule = proposal.get("rule_version")
    if proposal_rule is not None and proposal_rule != current_rule_version:
        return {"status": "stale", "reason": "rule_version_changed", "proposal_id": proposal.get("proposal_id"),
                "activation_requested": False, "external_mutation": "not_executed"}
    spec = proposal.get("production_spec")
    if not isinstance(spec, Mapping) or not spec:
        raise CustomProposalError("production_spec_required")
    return {"status": "pending_external", "proposal_id": proposal.get("proposal_id"),
            "account_id": proposal.get("account_id"), "marketplace_id": proposal.get("marketplace_id"),
            "product_id": proposal.get("product_id"), "revision": proposal.get("revision"),
            "production_spec": deepcopy(dict(spec)), "actor_id": actor_id,
            "authorization_ref": authorization_ref, "correlation_id": correlation_id,
            "verify_after": True, "activation_status": "not_started",
            "activation_requested": False, "external_mutation": "not_executed"}


__all__ = ["CustomProposalError", "create_custom_proposal", "revise_custom_proposal", "approve_custom_proposal", "prepare_custom_activation"]
