"""Versioned, evidence-bound diagnostic review (SPEC-13 / SPEC-25).

Facts and hypotheses arrive as authorized inputs. This module separates what
was observed from what remains a hypothesis and never calls a specialist or
executes a proposed action.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any


class DiagnosticReviewError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_CONTEXT_KEYS = ("operation_id", "account_id", "marketplace_id")
_RESOLUTION_STATES = {"confirmed", "discarded", "inconclusive"}
_EVIDENCE_STATES = {"active", "validated", "quarantined", "archived", "discarded"}
_USABLE_EVIDENCE_STATES = {"active", "validated"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DiagnosticReviewError(code)
    return value.strip()


def _strict_evidence_flag(value: Any) -> bool:
    if not isinstance(value, bool):
        raise DiagnosticReviewError("strict_evidence_invalid")
    return value


def _context(value: Any) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise DiagnosticReviewError("context_required")
    return {key: _text(value.get(key), f"{key}_required") for key in _CONTEXT_KEYS}


def _refs(value: Any, code: str = "evidence_refs_invalid") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise DiagnosticReviewError(code)
    result: list[str] = []
    for item in value:
        item = _text(item, code)
        if item not in result:
            result.append(item)
    return result


def _event(kind: str, *, correlation_id: str, **payload: Any) -> dict[str, Any]:
    result = {"kind": kind, "correlation_id": correlation_id}
    result.update(deepcopy(payload))
    return result


def _validate_review_evidence(review: Mapping[str, Any], refs: Sequence[str], *,
                              strict: bool, fact_ids: Sequence[str] | None = None,
                              hypothesis_id: str | None = None) -> None:
    """Validate refs against the review readback, not only its aggregate list.

    The aggregate ``evidence_refs`` field is kept for backwards compatibility,
    but cannot prove that a source is still usable.  Strict resolutions require
    an explicit local readback in ``evidence_records`` with status and scope.
    This keeps archived/quarantined evidence from silently confirming a claim.
    """
    known_refs = set(_refs(review.get("evidence_refs")))
    unknown = [ref for ref in refs if ref not in known_refs]
    if unknown:
        raise DiagnosticReviewError("evidence_not_linked")
    if not strict or not refs:
        return
    facts = review.get("facts", [])
    if not isinstance(facts, list):
        raise DiagnosticReviewError("facts_invalid")
    selected_fact_ids = set(fact_ids) if fact_ids is not None else None
    fact_refs: set[str] = set()
    for fact in facts:
        if not isinstance(fact, Mapping):
            raise DiagnosticReviewError("fact_must_be_object")
        if selected_fact_ids is not None and fact.get("fact_id") not in selected_fact_ids:
            continue
        fact_refs.update(_refs(fact.get("evidence_refs")))
    if hypothesis_id is not None:
        hypotheses = review.get("hypotheses", [])
        if not isinstance(hypotheses, list):
            raise DiagnosticReviewError("hypotheses_invalid")
        selected = next((item for item in hypotheses
                         if isinstance(item, Mapping) and item.get("hypothesis_id") == hypothesis_id), None)
        if selected is None:
            raise DiagnosticReviewError("hypothesis_not_found")
        fact_refs.update(_refs(selected.get("evidence_refs")))
    elif selected_fact_ids is None:
        hypotheses = review.get("hypotheses", [])
        if not isinstance(hypotheses, list):
            raise DiagnosticReviewError("hypotheses_invalid")
        for hypothesis in hypotheses:
            if not isinstance(hypothesis, Mapping):
                raise DiagnosticReviewError("hypothesis_must_be_object")
            fact_refs.update(_refs(hypothesis.get("evidence_refs")))
    if any(ref not in fact_refs for ref in refs):
        raise DiagnosticReviewError("evidence_not_linked")
    records = review.get("evidence_records")
    if not isinstance(records, Mapping):
        raise DiagnosticReviewError("evidence_status_unknown")
    scope = _context(review.get("context"))
    for ref in refs:
        record = records.get(ref)
        if not isinstance(record, Mapping):
            raise DiagnosticReviewError("evidence_status_unknown")
        record_id = record.get("evidence_id", record.get("id"))
        if record_id is not None and record_id != ref:
            raise DiagnosticReviewError("evidence_record_mismatch")
        status = record.get("status")
        if status not in _EVIDENCE_STATES:
            raise DiagnosticReviewError("evidence_status_invalid")
        if status not in _USABLE_EVIDENCE_STATES:
            raise DiagnosticReviewError("evidence_not_usable")
        record_context = record.get("context")
        if record_context is not None:
            if not isinstance(record_context, Mapping):
                raise DiagnosticReviewError("evidence_scope_denied")
            if any(record_context.get(key) != scope[key] for key in _CONTEXT_KEYS):
                raise DiagnosticReviewError("evidence_scope_denied")


def _contradictions(facts: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for fact in facts:
        grouped.setdefault(str(fact["name"]), []).append(fact)
    conflicts: list[dict[str, Any]] = []
    for name, candidates in grouped.items():
        values: list[Any] = []
        for candidate in candidates:
            value = candidate.get("value")
            if not any(value == existing for existing in values):
                values.append(deepcopy(value))
        if len(values) > 1 or any(candidate.get("status") == "disputed" for candidate in candidates):
            conflicts.append({"field": name, "fact_ids": [candidate["fact_id"] for candidate in candidates],
                              "values": values, "evidence_refs": list(dict.fromkeys(
                                  ref for candidate in candidates for ref in candidate.get("evidence_refs", []))),
                              "status": "unresolved", "resolution": None})
    return conflicts


def prepare_review(*, review_id: str, case: Mapping[str, Any], objective: str,
                   facts: Sequence[Mapping[str, Any]], hypotheses: Sequence[Any],
                   correlation_id: str, period: Mapping[str, Any] | None = None,
                   evidence_records: Mapping[str, Mapping[str, Any]] | None = None,
                   strict_evidence: bool = False) -> dict[str, Any]:
    """Prepare a bounded review, preserving missing evidence rather than guessing."""
    review_id = _text(review_id, "review_id_required")
    if not isinstance(case, Mapping):
        raise DiagnosticReviewError("case_required")
    case_id = _text(case.get("case_id", case.get("id")), "case_id_required")
    scope = _context(case.get("context"))
    objective = _text(objective, "objective_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    strict = _strict_evidence_flag(strict_evidence)
    if not isinstance(facts, (list, tuple)):
        raise DiagnosticReviewError("facts_invalid")
    if not isinstance(hypotheses, (list, tuple)) or not hypotheses:
        raise DiagnosticReviewError("hypotheses_required")
    if period is not None and not isinstance(period, Mapping):
        raise DiagnosticReviewError("period_invalid")
    if evidence_records is not None and not isinstance(evidence_records, Mapping):
        raise DiagnosticReviewError("evidence_records_invalid")
    normalized_facts: list[dict[str, Any]] = []
    missing: list[str] = []
    all_refs: list[str] = []
    seen_fact_ids: set[str] = set()
    for index, raw in enumerate(facts):
        if not isinstance(raw, Mapping):
            raise DiagnosticReviewError("fact_must_be_object")
        fact_id = _text(raw.get("fact_id", raw.get("id", f"fact-{index + 1}")), "fact_id_required")
        if fact_id in seen_fact_ids:
            raise DiagnosticReviewError("fact_id_duplicate")
        seen_fact_ids.add(fact_id)
        name = _text(raw.get("name", raw.get("attribute")), "fact_name_required")
        refs = _refs(raw.get("evidence_refs"))
        if not refs:
            missing.append(f"fact:{fact_id}:evidence")
        all_refs.extend(refs)
        normalized_facts.append({"fact_id": fact_id, "name": name, "value": deepcopy(raw.get("value")),
                                 "status": raw.get("status", "observed"), "observed_at": raw.get("observed_at"),
                                 "period": deepcopy(raw.get("period", period)), "evidence_refs": refs})
    normalized_hypotheses: list[dict[str, Any]] = []
    seen_hypothesis_ids: set[str] = set()
    for index, raw in enumerate(hypotheses):
        if isinstance(raw, str):
            text = _text(raw, "hypothesis_required")
            hypothesis_id = f"hyp-{index + 1}"
            hypothesis_refs: list[str] = []
        elif isinstance(raw, Mapping):
            hypothesis_id = _text(raw.get("hypothesis_id", raw.get("id", f"hyp-{index + 1}")), "hypothesis_id_required")
            text = _text(raw.get("text", raw.get("hypothesis")), "hypothesis_required")
            hypothesis_refs = _refs(raw.get("evidence_refs"))
        else:
            raise DiagnosticReviewError("hypothesis_must_be_text_or_object")
        if hypothesis_id in seen_hypothesis_ids:
            raise DiagnosticReviewError("hypothesis_id_duplicate")
        seen_hypothesis_ids.add(hypothesis_id)
        all_refs.extend(hypothesis_refs)
        normalized_hypotheses.append({"hypothesis_id": hypothesis_id, "text": text,
                                     "classification": "hypothesis", "explanation": None,
                                     "evidence_refs": hypothesis_refs})
    if not facts:
        missing.append("facts")
    missing = list(dict.fromkeys(missing))
    conflicts = _contradictions(normalized_facts)
    missing.extend(f"fact_conflict:{conflict['field']}" for conflict in conflicts)
    missing = list(dict.fromkeys(missing))
    result = {"review_id": review_id, "case_id": case_id, "context": scope, "objective": objective,
            "period": deepcopy(period), "facts": normalized_facts, "hypotheses": normalized_hypotheses,
            "evidence_refs": list(dict.fromkeys(all_refs)), "status": "waiting_data" if missing else "ready_for_review",
            "missing_data": missing, "conflicts": conflicts, "version": 1,
            "evidence_records": deepcopy(dict(evidence_records)) if evidence_records is not None else None,
            "events": [_event("DiagnosticReviewPrepared", correlation_id=correlation_id, review_id=review_id,
                               case_id=case_id, fact_count=len(normalized_facts), hypothesis_count=len(normalized_hypotheses))],
            "authorization_required": True, "evidence_validation": "strict" if strict else "legacy",
            "external_mutation": "not_executed"}
    if strict:
        _validate_review_evidence(result, result["evidence_refs"], strict=True)
    return result


def resolve_hypothesis(review: Mapping[str, Any], *, hypothesis_id: str, classification: str,
                       explanation: str, evidence_refs: Sequence[str], expected_version: int,
                       correlation_id: str, strict_evidence: bool = False,
                       strict_payload: bool = False) -> dict[str, Any]:
    """Resolve one hypothesis only with linked evidence and an expected version."""
    if not isinstance(review, Mapping):
        raise DiagnosticReviewError("review_required")
    _context(review.get("context"))
    hypothesis_id = _text(hypothesis_id, "hypothesis_id_required")
    explanation = _text(explanation, "explanation_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if classification not in _RESOLUTION_STATES:
        raise DiagnosticReviewError("classification_invalid")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise DiagnosticReviewError("review_version_invalid")
    if review.get("version") != expected_version:
        raise DiagnosticReviewError("concurrent_update")
    strict = _strict_evidence_flag(strict_evidence)
    if not isinstance(strict_payload, bool):
        raise DiagnosticReviewError("strict_payload_invalid")
    refs = _refs(evidence_refs)
    _validate_review_evidence(review, refs, strict=strict, hypothesis_id=hypothesis_id if strict else None)
    if classification == "confirmed" and not refs:
        raise DiagnosticReviewError("confirmation_evidence_required")
    if classification == "confirmed" and any(item.get("status") == "unresolved" for item in review.get("conflicts", [])):
        raise DiagnosticReviewError("fact_conflict_unresolved")
    hypotheses = deepcopy(review.get("hypotheses", []))
    if not isinstance(hypotheses, list):
        raise DiagnosticReviewError("hypotheses_invalid")
    selected = next((item for item in hypotheses if isinstance(item, Mapping) and item.get("hypothesis_id") == hypothesis_id), None)
    if selected is None:
        raise DiagnosticReviewError("hypothesis_not_found")
    if strict_payload and selected.get("classification") != "hypothesis":
        existing_refs = _refs(selected.get("evidence_refs"))
        if (selected.get("classification") == classification
                and selected.get("explanation") == explanation and existing_refs == refs):
            result = deepcopy(dict(review))
            result["hypothesis_resolution_deduplicated"] = True
            result["evidence_validation"] = "strict" if strict else "legacy"
            result["hypothesis_resolution_validation"] = "strict"
            return result
        raise DiagnosticReviewError("hypothesis_payload_conflict")
    selected.update({"classification": classification, "explanation": explanation, "evidence_refs": refs})
    result = deepcopy(dict(review))
    result["hypotheses"] = hypotheses
    result["evidence_validation"] = "strict" if strict else "legacy"
    result["hypothesis_resolution_validation"] = "strict" if strict_payload else "legacy"
    result["version"] = expected_version + 1
    unresolved = [item for item in hypotheses if item.get("classification") == "hypothesis"]
    result["status"] = "in_review" if unresolved else ("inconclusive" if any(item.get("classification") == "inconclusive" for item in hypotheses) else "resolved")
    result["events"] = [*deepcopy(review.get("events", [])), _event("HypothesisResolved", correlation_id=correlation_id,
                                                                       review_id=review.get("review_id"), hypothesis_id=hypothesis_id,
                                                                       classification=classification, evidence_refs=refs)]
    return result


def resolve_contradiction(review: Mapping[str, Any], *, field: str, selected_fact_id: str,
                          rationale: str, evidence_refs: Sequence[str], expected_version: int,
                          correlation_id: str, strict_evidence: bool = False,
                          strict_payload: bool = False) -> dict[str, Any]:
    """Record a supported choice without deleting either contradictory fact."""
    if not isinstance(review, Mapping):
        raise DiagnosticReviewError("review_required")
    _context(review.get("context"))
    field = _text(field, "field_required")
    selected_fact_id = _text(selected_fact_id, "selected_fact_id_required")
    rationale = _text(rationale, "rationale_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise DiagnosticReviewError("review_version_invalid")
    if review.get("version") != expected_version:
        raise DiagnosticReviewError("concurrent_update")
    strict = _strict_evidence_flag(strict_evidence)
    if not isinstance(strict_payload, bool):
        raise DiagnosticReviewError("strict_payload_invalid")
    refs = _refs(evidence_refs)
    if not refs:
        raise DiagnosticReviewError("contradiction_evidence_required")
    conflicts = deepcopy(review.get("conflicts", []))
    if not isinstance(conflicts, list):
        raise DiagnosticReviewError("conflicts_invalid")
    conflict = next((item for item in conflicts if isinstance(item, Mapping) and item.get("field") == field), None)
    if conflict is None:
        raise DiagnosticReviewError("contradiction_not_found")
    if selected_fact_id not in conflict.get("fact_ids", []):
        raise DiagnosticReviewError("selected_fact_not_in_conflict")
    _validate_review_evidence(review, refs, strict=strict,
                              fact_ids=conflict.get("fact_ids") if strict else None)
    if conflict.get("status") == "resolved":
        if strict_payload:
            existing_resolution = conflict.get("resolution")
            if not isinstance(existing_resolution, Mapping):
                raise DiagnosticReviewError("contradiction_payload_conflict")
            existing_refs = _refs(existing_resolution.get("evidence_refs"))
            if (existing_resolution.get("selected_fact_id") == selected_fact_id
                    and existing_resolution.get("rationale") == rationale
                    and existing_refs == refs):
                result = deepcopy(dict(review))
                result["contradiction_resolution_deduplicated"] = True
                result["evidence_validation"] = "strict" if strict else "legacy"
                result["contradiction_resolution_validation"] = "strict"
                return result
            raise DiagnosticReviewError("contradiction_payload_conflict")
        raise DiagnosticReviewError("contradiction_already_resolved")
    conflict["status"] = "resolved"
    conflict["resolution"] = {"selected_fact_id": selected_fact_id, "rationale": rationale, "evidence_refs": refs}
    result = deepcopy(dict(review))
    result["conflicts"] = conflicts
    result["evidence_validation"] = "strict" if strict else "legacy"
    result["contradiction_resolution_validation"] = "strict" if strict_payload else "legacy"
    result["missing_data"] = [item for item in result.get("missing_data", []) if item != f"fact_conflict:{field}"]
    result["version"] = expected_version + 1
    result["status"] = "waiting_data" if result["missing_data"] else "ready_for_review"
    result["events"] = [*deepcopy(review.get("events", [])), _event("ContradictionResolved", correlation_id=correlation_id,
                                                                       review_id=review.get("review_id"), field=field,
                                                                       selected_fact_id=selected_fact_id, evidence_refs=refs)]
    return result


def prepare_diagnostic_follow_up(review: Mapping[str, Any], *, follow_up_key: str,
                                 owner_id: str, next_action: str, questions: Sequence[str],
                                 expected_version: int, correlation_id: str,
                                 strict_payload: bool = False) -> dict[str, Any]:
    """Prepare bounded questions for an unresolved review; never marks it resolved."""
    if not isinstance(review, Mapping):
        raise DiagnosticReviewError("review_required")
    _context(review.get("context"))
    follow_up_key = _text(follow_up_key, "follow_up_key_required")
    owner_id = _text(owner_id, "follow_up_owner_required")
    next_action = _text(next_action, "follow_up_action_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if not isinstance(strict_payload, bool):
        raise DiagnosticReviewError("strict_payload_invalid")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise DiagnosticReviewError("review_version_invalid")
    if review.get("version") != expected_version:
        raise DiagnosticReviewError("concurrent_update")
    if review.get("status") in {"resolved", "confirmed"}:
        raise DiagnosticReviewError("review_already_resolved")
    questions = _refs(questions, "follow_up_questions_invalid")
    if not questions:
        raise DiagnosticReviewError("follow_up_questions_required")
    result = deepcopy(dict(review))
    existing = result.get("follow_up")
    if isinstance(existing, Mapping) and existing.get("follow_up_key") == follow_up_key:
        if strict_payload:
            existing_questions = _refs(existing.get("questions"), "follow_up_questions_invalid")
            if (existing.get("owner_id") != owner_id or existing.get("next_action") != next_action
                    or existing_questions != questions):
                raise DiagnosticReviewError("follow_up_payload_conflict")
        result["deduplicated_follow_up"] = True
        result["follow_up_validation"] = "strict" if strict_payload else "legacy"
        return result
    result["follow_up"] = {"follow_up_key": follow_up_key, "owner_id": owner_id, "next_action": next_action,
                            "questions": questions, "status": "planned", "review_resolved": False}
    result["version"] = expected_version + 1
    result["deduplicated_follow_up"] = False
    result["follow_up_validation"] = "strict" if strict_payload else "legacy"
    result["events"] = [*deepcopy(review.get("events", [])), _event("DiagnosticFollowUpPrepared",
                                                                       correlation_id=correlation_id,
                                                                       review_id=review.get("review_id"),
                                                                       owner_id=owner_id, next_action=next_action,
                                                                       questions=questions)]
    return result


__all__ = ["DiagnosticReviewError", "prepare_review", "resolve_hypothesis", "resolve_contradiction",
           "prepare_diagnostic_follow_up"]
