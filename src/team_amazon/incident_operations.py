"""Incident triage and restore/release gates (SPEC-10 S22)."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from .security import Redactor


class IncidentOperationsError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise IncidentOperationsError(code)
    return value.strip()


def _refs(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise IncidentOperationsError("evidence_refs_invalid")
    return list(dict.fromkeys(item.strip() for item in value if isinstance(item, str) and item.strip()))


def triage_incident(event: Mapping[str, Any], *, context: Mapping[str, Any], access_allowed: bool) -> dict[str, Any]:
    """Classify a supplied incident without exposing inaccessible details."""
    if not isinstance(event, Mapping) or not isinstance(context, Mapping):
        raise IncidentOperationsError("incident_inputs_required")
    if not access_allowed:
        return {"status": "access_denied", "incident_id": None, "details": None, "external_mutation": "not_executed"}
    incident_id = _text(event.get("incident_id"), "incident_id_required")
    observed_at = _text(event.get("observed_at"), "observed_at_required")
    try:
        datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError:
        raise IncidentOperationsError("observed_at_invalid") from None
    severity = event.get("severity", "normal")
    if severity not in {"critical", "high", "normal", "low"}:
        raise IncidentOperationsError("severity_invalid")
    source = event.get("source", "unknown")
    if source not in {"application", "queue", "storage", "connector", "account", "unknown"}:
        raise IncidentOperationsError("source_invalid")
    refs = _refs(event.get("evidence_refs"))
    missing: list[str] = []
    if not refs:
        missing.append("evidence_refs")
    if source == "unknown":
        missing.append("incident_source")
    route = {"application": "platform", "queue": "operations", "storage": "operations",
             "connector": "integrations", "account": "account_health", "unknown": "operations"}[source]
    status = "pending" if missing else "triaged"
    return {"status": status, "incident_id": incident_id, "severity": severity, "source": source,
            "route": route, "observed_at": observed_at, "evidence_refs": refs,
            "summary": Redactor.text(str(event.get("summary", "Incident observed."))),
            "missing_data": list(dict.fromkeys(missing)), "escalation_required": severity in {"critical", "high"},
            "next_action": "collect_evidence_or_classify" if missing else event.get("next_action", "review_and_assign"),
            "context": dict(context), "external_mutation": "not_executed"}


def assess_restore_gate(*, backup: Mapping[str, Any], restore: Mapping[str, Any], external_state_known: bool) -> dict[str, Any]:
    """Qualify release only after isolated restore and external-state reconciliation."""
    if not isinstance(backup, Mapping) or not isinstance(restore, Mapping):
        raise IncidentOperationsError("restore_inputs_required")
    blockers: list[str] = []
    if backup.get("status") != "validated":
        blockers.append("backup_not_validated")
    if restore.get("status") != "consistent":
        blockers.append("restore_not_consistent")
    if external_state_known is not True:
        blockers.append("external_state_unknown")
    return {"status": "blocked" if blockers else "eligible_for_release_review", "blockers": blockers,
            "audit_preserved": restore.get("audit_preserved") is True,
            "external_actions_replayed": False, "release_decision_required": True,
            "external_mutation": "not_executed"}


__all__ = ["IncidentOperationsError", "triage_incident", "assess_restore_gate"]
