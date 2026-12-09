"""Evidence-bound case outcome and learning contract (SPEC-25 / US-25-04)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
import hashlib
import json
from typing import Any


class CaseLearningError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_CONTEXT_KEYS = ("operation_id", "account_id", "marketplace_id")
_OUTCOME_STATES = {"confirmed", "unknown", "partial"}
_CONFIDENCE = {"observed", "supported", "limited"}
_EVIDENCE_STATES = {"active", "validated", "quarantined", "archived", "discarded"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CaseLearningError(code)
    return value.strip()


def _refs(value: Any, code: str = "evidence_refs_invalid") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise CaseLearningError(code)
    result: list[str] = []
    for item in value:
        item = _text(item, code)
        if item not in result:
            result.append(item)
    return result


def _context(value: Any) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise CaseLearningError("context_required")
    return {key: _text(value.get(key), f"{key}_required") for key in _CONTEXT_KEYS}


def _validate_strict_evidence(case: Mapping[str, Any], refs: Sequence[str],
                              scope: Mapping[str, str]) -> None:
    links = case.get("evidence_links", [])
    if not isinstance(links, list):
        raise CaseLearningError("evidence_links_invalid")
    by_id = {item.get("evidence_id"): item for item in links if isinstance(item, Mapping)
             and isinstance(item.get("evidence_id"), str)}
    if any(ref not in by_id for ref in refs):
        raise CaseLearningError("evidence_not_linked")
    for ref in refs:
        link = by_id[ref]
        if link.get("status") not in _EVIDENCE_STATES:
            raise CaseLearningError("evidence_status_invalid")
        if link.get("status") not in {"active", "validated"}:
            raise CaseLearningError("evidence_not_usable")
        for key in _CONTEXT_KEYS:
            linked_scope = link.get(key)
            if linked_scope is not None and linked_scope != scope[key]:
                raise CaseLearningError("evidence_scope_denied")


def consolidate_case_result(*, case: Mapping[str, Any], outcome_status: str,
                            outcome_summary: str, evidence_refs: Sequence[str],
                            limitations: Sequence[str], follow_up: Mapping[str, Any] | None,
                            learning: Sequence[Mapping[str, Any]], expected_version: int,
                            correlation_id: str, strict_evidence: bool = False) -> dict[str, Any]:
    """Prepare a final/inconclusive result without changing external state."""
    if not isinstance(case, Mapping):
        raise CaseLearningError("case_required")
    case_id = _text(case.get("case_id", case.get("id")), "case_id_required")
    scope = _context(case.get("context"))
    if outcome_status not in _OUTCOME_STATES:
        raise CaseLearningError("outcome_status_invalid")
    outcome_summary = _text(outcome_summary, "outcome_summary_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLearningError("case_version_invalid")
    if not isinstance(strict_evidence, bool):
        raise CaseLearningError("strict_evidence_invalid")
    if case.get("version") != expected_version:
        raise CaseLearningError("concurrent_update")
    refs = _refs(evidence_refs)
    limits = _refs(limitations, "limitations_invalid")
    if not isinstance(learning, (list, tuple)):
        raise CaseLearningError("learning_invalid")
    if follow_up is not None and not isinstance(follow_up, Mapping):
        raise CaseLearningError("follow_up_invalid")
    if outcome_status == "confirmed":
        if case.get("status") != "completed":
            raise CaseLearningError("confirmed_case_not_completed")
        tasks = case.get("tasks", [])
        if not isinstance(tasks, list) or any(not isinstance(task, Mapping) for task in tasks):
            raise CaseLearningError("tasks_invalid")
        if any(task.get("status") != "completed" or task.get("verified") is not True for task in tasks):
            raise CaseLearningError("tasks_not_verified")
        if not refs:
            raise CaseLearningError("confirmation_evidence_required")
        if follow_up is None:
            raise CaseLearningError("follow_up_required")
    else:
        if case.get("status") == "completed":
            raise CaseLearningError("unknown_result_cannot_close")
        if follow_up is None:
            raise CaseLearningError("follow_up_required")
        limits = list(dict.fromkeys([*limits, "resultado externo não confirmado"] if outcome_status == "unknown" else limits))
    if strict_evidence and refs:
        _validate_strict_evidence(case, refs, scope)
    known_refs = set(refs)
    normalized_learning: list[dict[str, Any]] = []
    if outcome_status == "confirmed":
        for item in learning:
            if not isinstance(item, Mapping):
                raise CaseLearningError("learning_item_invalid")
            statement = _text(item.get("statement"), "learning_statement_required")
            item_refs = _refs(item.get("evidence_refs"))
            if not item_refs or any(ref not in known_refs for ref in item_refs):
                raise CaseLearningError("learning_evidence_required")
            scope_label = _text(item.get("scope"), "learning_scope_required")
            confidence = item.get("confidence", "observed")
            if confidence not in _CONFIDENCE:
                raise CaseLearningError("learning_confidence_invalid")
            try:
                learning_id = hashlib.sha256(json.dumps({"statement": statement, "scope": scope_label,
                                                         "evidence_refs": item_refs}, sort_keys=True,
                                                        separators=(",", ":")).encode("utf-8")).hexdigest()
            except (TypeError, ValueError):
                raise CaseLearningError("learning_item_invalid") from None
            normalized_learning.append({"statement": statement, "scope": scope_label,
                                       "evidence_refs": item_refs, "confidence": confidence,
                                       "learning_id": learning_id})
    elif learning:
        limits = list(dict.fromkeys([*limits, "aprendizado aguardando verificação do resultado"]))
    follow_up_view = deepcopy(dict(follow_up)) if follow_up is not None else None
    if follow_up_view is not None:
        follow_up_view["required"] = True
    return {"case_id": case_id, "context": scope, "status": "resolved" if outcome_status == "confirmed" else "inconclusive",
            "outcome_status": outcome_status, "outcome_summary": outcome_summary, "result_known": outcome_status == "confirmed",
            "evidence_refs": refs, "limitations": limits, "follow_up": follow_up_view,
            "learning": normalized_learning, "version": expected_version + 1,
            "correlation_id": correlation_id, "authorization_required": True,
            "evidence_validation": "strict" if strict_evidence else "legacy",
            "external_mutation": "not_executed"}


__all__ = ["CaseLearningError", "consolidate_case_result"]
