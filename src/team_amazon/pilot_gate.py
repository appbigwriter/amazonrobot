"""Pilot-release qualification with explicit evidence and fail-closed gates."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any


class PilotGateError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def qualify_pilot(*, isolation_verified: bool, access_denial_verified: bool,
                  secret_redaction_verified: bool, audit_verified: bool,
                  restore_verified: bool, external_actions_unknown: bool,
                  evidence_refs: Sequence[str], available_evidence_refs: set[str],
                  actor_id: str) -> dict[str, Any]:
    """Evaluate a release checklist; incomplete evidence never becomes eligible."""
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PilotGateError("actor_required")
    if not isinstance(evidence_refs, (list, tuple)) or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
        raise PilotGateError("pilot_evidence_invalid")
    refs = list(dict.fromkeys(ref.strip() for ref in evidence_refs))
    missing_refs = [ref for ref in refs if ref not in available_evidence_refs]
    checks = {"isolation": isolation_verified, "access_denial": access_denial_verified,
              "secret_redaction": secret_redaction_verified, "audit": audit_verified,
              "restore": restore_verified}
    if any(not isinstance(value, bool) for value in checks.values()) or not isinstance(external_actions_unknown, bool):
        raise PilotGateError("pilot_check_invalid")
    blockers = [f"check:{name}" for name, passed in checks.items() if not passed]
    if not refs:
        blockers.append("evidence_refs_required")
    if missing_refs:
        blockers.append("evidence_scope_denied")
    if external_actions_unknown:
        blockers.append("external_actions_unknown")
    status = "eligible" if not blockers else "blocked"
    return {"status": status, "eligible": status == "eligible", "blockers": blockers,
            "checks": checks, "evidence_refs": refs, "missing_evidence_refs": missing_refs,
            "external_actions_unknown": external_actions_unknown, "actor_id": actor_id.strip(),
            "release_decision": "pilot_allowed" if status == "eligible" else "pilot_blocked",
            "external_mutation": False}


__all__ = ["PilotGateError", "qualify_pilot"]
