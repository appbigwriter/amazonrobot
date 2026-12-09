"""Review-only programs, enrollment proposals and support dossiers (SPEC-38)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .security import Redactor


class ProgramSupportError(ValueError):
    """Stable local contract error; no enrollment or message is sent."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


ELIGIBILITY = {"confirmed", "pending", "not_eligible", "unknown"}
AVAILABILITY = {"available", "unavailable", "unknown"}
RECOMMENDATIONS = {"suitable", "conditional", "unsuitable", "inconclusive"}
SEND_STATES = {"not_requested", "pending", "sent", "unknown"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProgramSupportError(code)
    return value.strip()


def _refs(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise ProgramSupportError("evidence_refs_invalid")
    return list(dict.fromkeys(ref for ref in value if isinstance(ref, str) and ref.strip()))


def assess_program(*, assessment_id: str, account_id: str, marketplace_id: str, program: str, need: str,
                   availability: str, eligibility: str, evidence_refs: list[str] | None,
                   economics_ref: str | None = None, requirements: list[str] | None = None,
                   alternatives: list[Mapping[str, Any]] | None = None,
                   local_marketplace_id: str | None = None) -> dict[str, Any]:
    """Assess a program without interpreting recommendation as enrollment."""
    assessment_id = _text(assessment_id, "assessment_id_required")
    account_id = _text(account_id, "account_id_required")
    marketplace_id = _text(marketplace_id, "marketplace_id_required")
    program = _text(program, "program_required")
    need = _text(need, "need_required")
    if availability not in AVAILABILITY:
        raise ProgramSupportError("availability_invalid")
    if eligibility not in ELIGIBILITY:
        raise ProgramSupportError("eligibility_invalid")
    refs = _refs(evidence_refs)
    requirements = requirements or []
    if not isinstance(requirements, list) or any(not isinstance(item, str) for item in requirements):
        raise ProgramSupportError("requirements_invalid")
    missing: list[str] = []
    if not refs:
        missing.append("evidence_refs")
    if availability == "unknown":
        missing.append("regional_availability")
    if eligibility in {"unknown", "pending"}:
        missing.append("eligibility")
    if economics_ref is None:
        missing.append("economics_ref")
    if local_marketplace_id is not None and local_marketplace_id != marketplace_id:
        availability = "unavailable"
        missing.append("local_marketplace_validation")
    if availability == "unavailable" or eligibility == "not_eligible":
        recommendation = "unsuitable"
    elif missing:
        recommendation = "inconclusive" if not (availability == "available" and eligibility == "confirmed") else "conditional"
    else:
        recommendation = "suitable"
    return {"assessment_id": assessment_id, "account_id": account_id, "marketplace_id": marketplace_id,
            "program": program, "need": need, "availability": availability, "eligibility": eligibility,
            "economics_ref": economics_ref, "requirements": list(requirements),
            "recommendation": recommendation, "evidence_refs": refs, "missing_data": list(dict.fromkeys(missing)),
            "alternatives": [dict(item) for item in (alternatives or []) if isinstance(item, Mapping)],
            "proposal_ref": None, "enrollment_requested": False, "external_mutation": "not_executed"}


def prepare_support_dossier(*, case_id: str, account_id: str, marketplace_id: str, recipient: str,
                            channel: str, body: str, evidence_refs: list[str], attachments: list[str] | None = None,
                            authorization_ref: str | None = None, version: str = "v1") -> dict[str, Any]:
    """Create a minimized, redacted support draft; sending is separate."""
    case_id = _text(case_id, "case_id_required")
    account_id = _text(account_id, "account_id_required")
    marketplace_id = _text(marketplace_id, "marketplace_id_required")
    recipient = _text(recipient, "support_recipient_required")
    channel = _text(channel, "support_channel_required")
    body = _text(body, "support_body_required")
    version = _text(version, "support_version_required")
    refs = _refs(evidence_refs)
    if not refs:
        raise ProgramSupportError("support_evidence_required")
    if attachments is None:
        attachments = []
    if not isinstance(attachments, list) or any(not isinstance(item, str) or not item.strip() for item in attachments):
        raise ProgramSupportError("support_attachments_invalid")
    return {"case_id": case_id, "account_id": account_id, "marketplace_id": marketplace_id,
            "recipient": recipient, "channel": channel, "body": Redactor.text(body),
            "evidence_refs": refs, "attachments": list(dict.fromkeys(attachments)), "version": version,
            "authorization_ref": authorization_ref, "send_status": "pending" if authorization_ref else "not_requested",
            "external_reference": None, "external_mutation": "not_executed"}


def record_support_event(dossier: Mapping[str, Any], *, send_status: str, observed_at: str,
                         external_reference: str | None = None, response_status: str | None = None,
                         resolution_confirmed: bool = False) -> dict[str, Any]:
    """Record an observed external/assisted state without inferring resolution."""
    if not isinstance(dossier, Mapping):
        raise ProgramSupportError("support_dossier_required")
    if send_status not in SEND_STATES:
        raise ProgramSupportError("send_status_invalid")
    observed_at = _text(observed_at, "support_observed_at_required")
    if send_status == "sent" and not isinstance(external_reference, str):
        raise ProgramSupportError("external_reference_required")
    if response_status is not None and not isinstance(response_status, str):
        raise ProgramSupportError("response_status_invalid")
    resolution = "resolved" if resolution_confirmed and response_status in {"resolved", "regularized"} else (
        "verifying" if send_status in {"sent", "unknown"} or response_status else "unresolved")
    result = dict(dossier)
    result.update({"send_status": send_status, "observed_at": observed_at,
                   "external_reference": external_reference, "response_status": response_status,
                   "resolution_status": resolution, "external_mutation": "not_executed"})
    return result


__all__ = ["ProgramSupportError", "assess_program", "prepare_support_dossier", "record_support_event"]
