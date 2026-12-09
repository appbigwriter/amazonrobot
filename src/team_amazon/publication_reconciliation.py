"""Reconcile assisted listing publication without claiming success prematurely."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from copy import deepcopy
from typing import Any


class PublicationReconciliationError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PublicationReconciliationError(code)
    return value.strip()


def _timestamp(value: Any) -> str:
    text = _text(value, "observed_at_required")
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise PublicationReconciliationError("observed_at_invalid") from None
    return text


def _refs(value: Any, code: str = "evidence_refs_invalid") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise PublicationReconciliationError(code)
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise PublicationReconciliationError(code)
        if item.strip() not in result:
            result.append(item.strip())
    return result


def _field_evidence(value: Any) -> dict[str, list[str]]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise PublicationReconciliationError("field_evidence_invalid")
    result: dict[str, list[str]] = {}
    for field, refs in value.items():
        if not isinstance(field, str) or not field.strip():
            raise PublicationReconciliationError("field_evidence_field_invalid")
        result[field.strip()] = _refs(refs, "field_evidence_refs_invalid")
    return result


def reconcile_publication(handoff: Mapping[str, Any], *, provider_status: str,
                          observed: Mapping[str, Any] | None, observed_at: str,
                          idempotency_key: str, attempt_id: str,
                          previous_attempts: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Reconcile one assisted attempt; no provider call or retry is performed."""
    if not isinstance(handoff, Mapping):
        raise PublicationReconciliationError("handoff_required")
    if handoff.get("status") != "pending_external":
        raise PublicationReconciliationError("handoff_not_pending")
    if provider_status not in {"accepted", "rejected", "timeout", "unknown"}:
        raise PublicationReconciliationError("provider_status_invalid")
    observed_at = _timestamp(observed_at)
    idempotency_key = _text(idempotency_key, "idempotency_key_required")
    attempt_id = _text(attempt_id, "attempt_id_required")
    for previous in previous_attempts:
        if isinstance(previous, Mapping) and previous.get("idempotency_key") == idempotency_key:
            return {"status": "duplicate_attempt", "duplicate_of": previous.get("attempt_id"),
                    "attempt_id": previous.get("attempt_id"), "idempotency_key": idempotency_key,
                    "external_mutation": "not_executed"}
    changes = handoff.get("changes")
    if not isinstance(changes, list) or not changes:
        raise PublicationReconciliationError("handoff_changes_required")
    result: dict[str, Any] = {"attempt_id": attempt_id, "idempotency_key": idempotency_key,
                              "provider_status": provider_status, "observed_at": observed_at,
                              "proposal_id": handoff.get("proposal_id"), "dispatch_status": provider_status,
                              "external_mutation": "not_executed", "confirmation": "unknown", "missing_fields": [],
                              "pending_fields": [], "evidence_refs": [], "field_evidence": {},
                              "missing_data": []}
    if provider_status == "rejected":
        result.update({"status": "rejected", "confirmation": "not_confirmed", "next_action": "review_provider_reason"})
        return result
    if provider_status in {"timeout", "unknown"}:
        result.update({"status": "unknown", "next_action": "reconcile_provider_before_retry",
                       "retry": "idempotency_reconcile_first", "missing_data": ["confirmation_readback"]})
        return result
    # Accepted by a provider is only a dispatch fact.  Confirmation requires a
    # later read of the same base and every proposed value.
    if not isinstance(observed, Mapping):
        result.update({"status": "awaiting_confirmation", "next_action": "read_listing_again",
                       "retry": False, "missing_data": ["confirmation_readback"]})
        return result
    result["evidence_refs"] = _refs(observed.get("evidence_refs"))
    result["field_evidence"] = _field_evidence(observed.get("field_evidence"))
    if observed.get("base_version") != handoff.get("base_version"):
        result.update({"status": "stale", "confirmation": "not_confirmed",
                       "next_action": "prepare_new_diff", "missing_data": ["base_version_revalidation"]})
        return result
    observed_fields = observed.get("fields", {})
    if not isinstance(observed_fields, Mapping):
        raise PublicationReconciliationError("observed_fields_invalid")
    mismatches: list[str] = []
    for change in changes:
        if not isinstance(change, Mapping):
            raise PublicationReconciliationError("handoff_change_invalid")
        field = _text(change.get("field"), "change_field_required")
        if observed_fields.get(field) != change.get("to"):
            mismatches.append(field)
    if mismatches:
        missing_evidence = [field for field in mismatches if not result["field_evidence"].get(field)]
        result.update({"status": "partial", "confirmation": "not_confirmed", "missing_fields": mismatches,
                       "pending_fields": mismatches, "missing_evidence": missing_evidence,
                       "next_action": "review_partial_application"})
        return result
    result.update({"status": "confirmed", "confirmation": "observed", "next_action": "close_after_audit",
                   "retry": False})
    return result


__all__ = ["PublicationReconciliationError", "reconcile_publication"]
