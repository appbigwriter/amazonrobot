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
_RECOMMENDATION_ORDER = {"suitable": 0, "conditional": 1, "inconclusive": 2, "unsuitable": 3}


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


def compare_programs(assessments: list[Mapping[str, Any]], *, account_id: str,
                     marketplace_id: str, need: str) -> dict[str, Any]:
    """Build a context-bound program matrix without enrolling anything."""
    if not isinstance(assessments, list) or any(not isinstance(item, Mapping) for item in assessments):
        raise ProgramSupportError("assessments_invalid")
    account_id = _text(account_id, "account_id_required")
    marketplace_id = _text(marketplace_id, "marketplace_id_required")
    need = _text(need, "need_required")
    options: list[dict[str, Any]] = []
    missing: list[str] = []
    for item in assessments:
        if item.get("account_id") != account_id or item.get("marketplace_id") != marketplace_id:
            raise ProgramSupportError("assessment_context_mismatch")
        if item.get("need") != need:
            raise ProgramSupportError("assessment_need_mismatch")
        recommendation = item.get("recommendation")
        if recommendation not in RECOMMENDATIONS:
            raise ProgramSupportError("recommendation_invalid")
        if item.get("missing_data"):
            missing.extend(str(ref) for ref in item["missing_data"] if isinstance(ref, str))
        options.append({"assessment_id": item.get("assessment_id"), "program": item.get("program"),
                        "recommendation": recommendation, "availability": item.get("availability"),
                        "eligibility": item.get("eligibility"), "requirements": list(item.get("requirements", [])),
                        "evidence_refs": list(item.get("evidence_refs", [])), "economics_ref": item.get("economics_ref"),
                        "missing_data": list(item.get("missing_data", []))})
    options.sort(key=lambda item: (_RECOMMENDATION_ORDER[item["recommendation"]], str(item.get("program", ""))))
    recommended = next((item for item in options if item["recommendation"] in {"suitable", "conditional"}), None)
    ready_option = next((item for item in options if item["recommendation"] == "suitable" and not item["missing_data"]), None)
    return {"status": "ready" if ready_option is not None else "inconclusive",
            "account_id": account_id, "marketplace_id": marketplace_id, "need": need,
            "options": options, "recommended_assessment_id": recommended.get("assessment_id") if recommended else None,
            "missing_data": list(dict.fromkeys(missing)), "enrollment_requested": False,
            "external_mutation": "not_executed"}


def review_support_dossier(dossier: Mapping[str, Any], *, context: Mapping[str, Any],
                           reviewer_id: str, approved: bool = False) -> dict[str, Any]:
    """Review a support draft while keeping approval and dispatch separate."""
    if not isinstance(dossier, Mapping) or not isinstance(context, Mapping):
        raise ProgramSupportError("support_review_required")
    reviewer_id = _text(reviewer_id, "reviewer_id_required")
    if dossier.get("account_id") != context.get("account_id") or dossier.get("marketplace_id") != context.get("marketplace_id"):
        raise ProgramSupportError("support_context_mismatch")
    refs = _refs(dossier.get("evidence_refs"))
    if not refs:
        raise ProgramSupportError("support_evidence_required")
    body = dossier.get("body")
    if not isinstance(body, str) or not body.strip():
        raise ProgramSupportError("support_body_required")
    if len(body) > 20_000:
        raise ProgramSupportError("support_body_too_large")
    attachments = dossier.get("attachments", [])
    if not isinstance(attachments, list) or any(not isinstance(item, str) or not item.strip() for item in attachments):
        raise ProgramSupportError("support_attachments_invalid")
    authorization_ref = dossier.get("authorization_ref")
    if authorization_ref is not None:
        authorization_ref = _text(authorization_ref, "authorization_ref_invalid")
    result = dict(dossier)
    result.update({"body": Redactor.text(body), "evidence_refs": refs,
                   "attachments": list(dict.fromkeys(attachments)), "reviewed_by": reviewer_id,
                   "review_status": "approved" if approved and authorization_ref else "pending_authorization",
                   "authorization_ref": authorization_ref, "send_status": "pending" if authorization_ref else "not_requested",
                   "external_mutation": "not_executed"})
    if approved and not authorization_ref:
        result["missing_data"] = ["authorization_ref"]
    else:
        result["missing_data"] = []
    return result


__all__ = ["ProgramSupportError", "assess_program", "prepare_support_dossier", "record_support_event",
           "compare_programs", "review_support_dossier"]
