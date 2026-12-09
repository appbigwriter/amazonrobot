"""Pure, context-scoped case lifecycle contract (SPEC-06).

This module prepares immutable-ish dictionaries for a repository adapter. It
does not persist, notify, call providers, or decide that a hypothesis is true
without evidence. The service layer can map the returned events to its own
transaction and audit tables.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
import hashlib
import json
import math
from typing import Any


class CaseLifecycleError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_CONTEXT_KEYS = ("operation_id", "account_id", "marketplace_id")
_TERMINAL = {"completed", "cancelled"}
_EVIDENCE_STATES = {"active", "validated", "quarantined", "archived", "discarded"}
_TASK_ALLOWED = {
    "ready": {"in_progress", "blocked", "cancelled", "completed"},
    "in_progress": {"waiting_information", "blocked", "completed", "failed", "cancelled"},
    "waiting_information": {"ready", "blocked", "cancelled"},
    "blocked": {"ready", "in_progress", "cancelled"},
    "failed": {"ready", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}
_ALLOWED = {
    "detected": {"investigating", "waiting_information", "cancelled"},
    "investigating": {"prepared", "blocked", "waiting_information", "cancelled"},
    "prepared": {"awaiting_approval", "executing", "blocked", "cancelled"},
    "awaiting_approval": {"executing", "blocked", "cancelled"},
    "executing": {"verification", "execution_failed", "blocked", "cancelled"},
    "verification": {"completed", "investigating", "blocked", "cancelled"},
    "waiting_information": {"investigating", "blocked", "cancelled"},
    "blocked": {"investigating", "cancelled"},
    "execution_failed": {"investigating", "cancelled"},
}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CaseLifecycleError(code)
    return value.strip()


def _context(value: Any) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise CaseLifecycleError("context_required")
    return {key: _text(value.get(key), f"{key}_required") for key in _CONTEXT_KEYS}


def _strings(value: Any, code: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise CaseLifecycleError(code)
    result: list[str] = []
    for item in value:
        item = _text(item, code)
        if item not in result:
            result.append(item)
    return result


def _fingerprint(*, issue: str, product_ids: Sequence[str], period: Mapping[str, Any] | None) -> str:
    try:
        raw = json.dumps({"issue": issue, "product_ids": list(product_ids), "period": period},
                         ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        raise CaseLifecycleError("case_payload_invalid") from None
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _event(kind: str, *, correlation_id: str, actor_id: str | None = None, **payload: Any) -> dict[str, Any]:
    result = {"kind": kind, "correlation_id": correlation_id}
    if actor_id is not None:
        result["actor_id"] = actor_id
    result.update(deepcopy(payload))
    return result


def _ensure_usable_evidence(case: Mapping[str, Any], refs: Sequence[str]) -> None:
    """Reject only known quarantined/discarded refs; unknown refs remain external inputs."""
    links = case.get("evidence_links", [])
    if not isinstance(links, list):
        raise CaseLifecycleError("evidence_links_invalid")
    unusable = {item.get("evidence_id") for item in links if isinstance(item, Mapping)
                and item.get("status") in {"quarantined", "archived", "discarded"}}
    blocked = [ref for ref in refs if ref in unusable]
    if blocked:
        raise CaseLifecycleError("evidence_not_usable")


def _strict_evidence_flag(value: Any) -> bool:
    if not isinstance(value, bool):
        raise CaseLifecycleError("strict_evidence_invalid")
    return value


def validate_case_evidence_refs(case: Mapping[str, Any], evidence_refs: Sequence[str], *,
                                hypothesis_id: str | None = None) -> dict[str, Any]:
    """Strictly validate linked, usable evidence before a case decision.

    Legacy lifecycle operations may accept unresolved IDs for a future adapter;
    this explicit contract is for callers that require local proof now.
    """
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    scope = _context(case.get("context"))
    refs = _strings(evidence_refs, "evidence_refs_invalid")
    if hypothesis_id is not None:
        hypothesis_id = _text(hypothesis_id, "hypothesis_id_required")
        hypotheses = case.get("hypotheses", [])
        if not isinstance(hypotheses, list) or not any(
                isinstance(item, Mapping) and item.get("id") == hypothesis_id for item in hypotheses):
            raise CaseLifecycleError("hypothesis_not_found")
    if not refs:
        return {"status": "missing", "evidence_refs": [],
                "pending": ["evidence_required"], "external_mutation": False}
    links = case.get("evidence_links", [])
    if not isinstance(links, list):
        raise CaseLifecycleError("evidence_links_invalid")
    by_id = {item.get("evidence_id"): item for item in links if isinstance(item, Mapping)
             and isinstance(item.get("evidence_id"), str)}
    missing = [ref for ref in refs if ref not in by_id]
    if missing:
        raise CaseLifecycleError("evidence_not_linked")
    for ref in refs:
        link = by_id[ref]
        if hypothesis_id is not None and link.get("hypothesis_id") != hypothesis_id:
            raise CaseLifecycleError("evidence_hypothesis_mismatch")
        status = link.get("status")
        if status not in _EVIDENCE_STATES:
            raise CaseLifecycleError("evidence_status_invalid")
        if status not in {"active", "validated"}:
            raise CaseLifecycleError("evidence_not_usable")
        for key in _CONTEXT_KEYS:
            linked_scope = link.get(key)
            if linked_scope is not None and linked_scope != scope[key]:
                raise CaseLifecycleError("evidence_scope_denied")
    return {"status": "usable", "evidence_refs": refs, "pending": [],
            "external_mutation": False}


def _check_optional_version(case: Mapping[str, Any], expected_version: int | None) -> None:
    if expected_version is None:
        return
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")


def open_case(*, case_id: str, context: Mapping[str, Any], issue: str,
              hypotheses: Sequence[str], product_ids: Sequence[str] = (),
              period: Mapping[str, Any] | None = None, evidence_refs: Sequence[str] = (),
              idempotency_key: str, correlation_id: str, actor_id: str,
              existing_cases: Sequence[Mapping[str, Any]] = (),
              strict_idempotency: bool = False) -> dict[str, Any]:
    """Create a detected case or return a matching open case without duplication."""
    case_id = _text(case_id, "case_id_required")
    scope = _context(context)
    issue = _text(issue, "issue_required")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    idempotency_key = _text(idempotency_key, "idempotency_key_required")
    if not isinstance(strict_idempotency, bool):
        raise CaseLifecycleError("strict_idempotency_invalid")
    product_ids = _strings(product_ids, "product_ids_invalid")
    evidence_refs = _strings(evidence_refs, "evidence_refs_invalid")
    if not isinstance(hypotheses, (list, tuple)) or not hypotheses:
        raise CaseLifecycleError("hypotheses_required")
    normalized_hypotheses = []
    for index, hypothesis in enumerate(hypotheses):
        normalized_hypotheses.append({"id": f"hyp-{index + 1}", "text": _text(hypothesis, "hypothesis_required"),
                                      "classification": "hypothesis", "evidence_refs": []})
    if period is not None and not isinstance(period, Mapping):
        raise CaseLifecycleError("period_invalid")
    fingerprint = _fingerprint(issue=issue, product_ids=product_ids, period=period)
    for previous in existing_cases:
        if not isinstance(previous, Mapping):
            continue
        if previous.get("context") != scope:
            continue
        if previous.get("idempotency_key") == idempotency_key:
            if strict_idempotency:
                previous_hypotheses = [item.get("text") for item in previous.get("hypotheses", [])
                                       if isinstance(item, Mapping)]
                previous_products = _strings(previous.get("product_ids", []), "product_ids_invalid")
                previous_evidence = _strings(previous.get("evidence_refs", []), "evidence_refs_invalid")
                if (previous.get("issue") != issue or previous_hypotheses != [item["text"] for item in normalized_hypotheses]
                        or previous_products != product_ids or previous.get("period") != period
                        or previous_evidence != evidence_refs):
                    raise CaseLifecycleError("idempotency_payload_conflict")
            result = deepcopy(dict(previous))
            result["deduplicated"] = True
            result["duplicate_of"] = previous.get("case_id")
            return result
        if (previous.get("recurrence_fingerprint") == fingerprint
                and previous.get("status") not in _TERMINAL):
            if strict_idempotency:
                previous_hypotheses = [item.get("text") for item in previous.get("hypotheses", [])
                                       if isinstance(item, Mapping)]
                previous_evidence = _strings(previous.get("evidence_refs", []), "evidence_refs_invalid")
                if (previous_hypotheses != [item["text"] for item in normalized_hypotheses]
                        or previous_evidence != evidence_refs):
                    raise CaseLifecycleError("recurrence_payload_conflict")
            result = deepcopy(dict(previous))
            result["deduplicated"] = True
            result["duplicate_of"] = previous.get("case_id")
            result["recurrence"] = "existing_open_case"
            return result
    return {
        "case_id": case_id, "context": scope, "issue": issue, "period": deepcopy(period),
        "product_ids": product_ids, "evidence_refs": evidence_refs, "hypotheses": normalized_hypotheses,
        "status": "detected", "verified": False, "version": 1,
        "idempotency_key": idempotency_key, "recurrence_fingerprint": fingerprint,
        "tasks": [], "evidence_links": [],
        "events": [_event("CaseCreated", correlation_id=correlation_id, actor_id=actor_id,
                           case_id=case_id, evidence_refs=evidence_refs)],
        "deduplicated": False, "external_mutation": "not_executed",
    }


def _task_graph(tasks: Sequence[Mapping[str, Any]]) -> dict[str, set[str]]:
    graph: dict[str, set[str]] = {}
    for task in tasks:
        if not isinstance(task, Mapping):
            raise CaseLifecycleError("task_invalid")
        task_id = _text(task.get("task_id"), "task_id_required")
        dependencies = set(_strings(task.get("depends_on", []), "dependencies_invalid"))
        graph[task_id] = dependencies
    for task_id, dependencies in graph.items():
        unknown = dependencies.difference(graph)
        if unknown:
            raise CaseLifecycleError("dependency_unknown")
        if task_id in dependencies:
            raise CaseLifecycleError("dependency_cycle")
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visiting:
            raise CaseLifecycleError("dependency_cycle")
        if node in visited:
            return
        visiting.add(node)
        for dependency in graph[node]:
            visit(dependency)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        visit(node)
    return graph


def add_case_task(case: Mapping[str, Any], *, task_id: str, title: str, assignee: str,
                  criterion: str, correlation_id: str, depends_on: Sequence[str] = (),
                  priority: int = 0, expected_version: int | None = None) -> dict[str, Any]:
    """Add a responsible task and derive readiness from a validated DAG."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    if case.get("status") in _TERMINAL:
        raise CaseLifecycleError("case_terminal")
    _check_optional_version(case, expected_version)
    case_id = _text(case.get("case_id"), "case_id_required")
    task_id, title, assignee, criterion = (_text(task_id, "task_id_required"), _text(title, "task_title_required"),
                                           _text(assignee, "task_assignee_required"), _text(criterion, "task_criterion_required"))
    correlation_id = _text(correlation_id, "correlation_id_required")
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise CaseLifecycleError("task_priority_invalid")
    tasks = deepcopy(case.get("tasks", []))
    if not isinstance(tasks, list) or any(not isinstance(item, Mapping) for item in tasks):
        raise CaseLifecycleError("tasks_invalid")
    if any(item.get("task_id") == task_id for item in tasks):
        raise CaseLifecycleError("task_duplicate")
    dependencies = _strings(depends_on, "dependencies_invalid")
    candidate = {"task_id": task_id, "case_id": case_id, "title": title, "assignee": assignee,
                 "criterion": criterion, "priority": priority, "depends_on": dependencies, "status": "blocked"}
    graph = _task_graph([*tasks, candidate])
    by_id = {str(item["task_id"]): item for item in tasks}
    candidate["status"] = "ready" if all(by_id[dependency].get("status") == "completed" for dependency in graph[task_id]) else "blocked"
    result = deepcopy(dict(case))
    result["tasks"] = [*tasks, candidate]
    result["version"] = int(case.get("version", 0)) + 1
    result["events"] = [*deepcopy(case.get("events", [])), _event("TaskCreated", correlation_id=correlation_id,
                                                                    case_id=case_id, task_id=task_id,
                                                                    status=candidate["status"])]
    return result


def update_case_task(case: Mapping[str, Any], *, task_id: str, target_status: str,
                     expected_version: int, actor_id: str, correlation_id: str,
                     reason: str | None = None, evidence_refs: Sequence[str] = (),
                     strict_evidence: bool = False) -> dict[str, Any]:
    """Transition a task and release dependents only after verified completion."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    if case.get("status") in _TERMINAL:
        raise CaseLifecycleError("case_terminal")
    task_id = _text(task_id, "task_id_required")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if target_status not in _TASK_ALLOWED:
        raise CaseLifecycleError("task_status_invalid")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")
    refs = _strings(evidence_refs, "evidence_refs_invalid")
    strict = _strict_evidence_flag(strict_evidence)
    if strict:
        validate_case_evidence_refs(case, refs)
    _ensure_usable_evidence(case, refs)
    tasks = deepcopy(case.get("tasks", []))
    if not isinstance(tasks, list) or any(not isinstance(item, Mapping) for item in tasks):
        raise CaseLifecycleError("tasks_invalid")
    selected = next((item for item in tasks if item.get("task_id") == task_id), None)
    if selected is None:
        raise CaseLifecycleError("task_not_found")
    current_status = selected.get("status")
    if target_status not in _TASK_ALLOWED.get(current_status, set()):
        raise CaseLifecycleError("invalid_task_transition")
    dependencies = selected.get("depends_on", [])
    by_id = {item.get("task_id"): item for item in tasks}
    if target_status in {"in_progress", "completed"} and any(by_id.get(dep, {}).get("status") != "completed" for dep in dependencies):
        raise CaseLifecycleError("dependency_pending")
    reason_text = reason.strip() if isinstance(reason, str) and reason.strip() else None
    if target_status in {"blocked", "cancelled", "failed", "waiting_information"} and not reason_text:
        raise CaseLifecycleError("task_reason_required")
    if target_status == "completed" and not refs:
        raise CaseLifecycleError("task_completion_evidence_required")
    selected["status"] = target_status
    if reason_text:
        selected["reason"] = reason_text
    if target_status == "completed":
        selected["completion_evidence_refs"] = refs
        selected["verified"] = False
    for dependent in tasks:
        if dependent.get("status") == "blocked" and all(by_id.get(dep, {}).get("status") == "completed"
                                                         and by_id.get(dep, {}).get("verified") is True
                                                         for dep in dependent.get("depends_on", [])):
            dependent["status"] = "ready"
            dependent["unblocked_by"] = task_id
    result = deepcopy(dict(case))
    result["tasks"] = tasks
    result["version"] = expected_version + 1
    result["events"] = [*deepcopy(case.get("events", [])), _event("TaskTransitioned", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    task_id=task_id, from_status=current_status,
                                                                    to_status=target_status, reason=reason_text,
                                                                    evidence_refs=refs)]
    result["evidence_validation"] = "strict" if strict else "legacy"
    return result


def verify_case_task(case: Mapping[str, Any], *, task_id: str, observed_status: str,
                     criterion_met: bool | None, evidence_refs: Sequence[str],
                     expected_version: int, actor_id: str, correlation_id: str,
                     strict_evidence: bool = False) -> dict[str, Any]:
    """Record independent task readback; only confirmed criteria release dependents."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    if case.get("status") in _TERMINAL:
        raise CaseLifecycleError("case_terminal")
    task_id = _text(task_id, "task_id_required")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if observed_status not in {"confirmed", "partial", "unknown"}:
        raise CaseLifecycleError("verification_status_invalid")
    if isinstance(criterion_met, bool) is False and criterion_met is not None:
        raise CaseLifecycleError("criterion_result_invalid")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")
    refs = _strings(evidence_refs, "evidence_refs_invalid")
    strict = _strict_evidence_flag(strict_evidence)
    if strict:
        validate_case_evidence_refs(case, refs)
    _ensure_usable_evidence(case, refs)
    if observed_status in {"confirmed", "partial"} and not refs:
        raise CaseLifecycleError("verification_evidence_required")
    if observed_status == "confirmed" and criterion_met is not True:
        raise CaseLifecycleError("criterion_not_confirmed")
    tasks = deepcopy(case.get("tasks", []))
    if not isinstance(tasks, list) or any(not isinstance(item, Mapping) for item in tasks):
        raise CaseLifecycleError("tasks_invalid")
    selected = next((item for item in tasks if item.get("task_id") == task_id), None)
    if selected is None:
        raise CaseLifecycleError("task_not_found")
    if selected.get("status") != "completed":
        raise CaseLifecycleError("task_not_completed")
    selected["verified"] = observed_status == "confirmed"
    selected["verification_status"] = observed_status
    selected["verification_evidence_refs"] = refs
    selected["criterion_met"] = criterion_met
    by_id = {item.get("task_id"): item for item in tasks}
    for dependent in tasks:
        if dependent.get("status") == "blocked" and all(by_id.get(dep, {}).get("status") == "completed"
                                                         and by_id.get(dep, {}).get("verified") is True
                                                         for dep in dependent.get("depends_on", [])):
            dependent["status"] = "ready"
            dependent["unblocked_by"] = task_id
    result = deepcopy(dict(case))
    result["tasks"] = tasks
    result["version"] = expected_version + 1
    result["events"] = [*deepcopy(case.get("events", [])), _event("TaskVerificationRecorded", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    task_id=task_id, observed_status=observed_status,
                                                                    criterion_met=criterion_met, evidence_refs=refs)]
    result["verification_missing_data"] = ["verification_readback"] if observed_status == "unknown" else []
    result["evidence_validation"] = "strict" if strict else "legacy"
    return result


def prioritize_case_task(case: Mapping[str, Any], *, task_id: str, expected_version: int,
                        impact: float, urgency: float, confidence: float, cost: float,
                        effort: float, criticality: float = 0.0,
                        actor_id: str, correlation_id: str) -> dict[str, Any]:
    """Score a task with bounded finite inputs; priority never dispatches work."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    if case.get("status") in _TERMINAL:
        raise CaseLifecycleError("case_terminal")
    task_id = _text(task_id, "task_id_required")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")
    values = {"impact": impact, "urgency": urgency, "confidence": confidence, "cost": cost,
              "effort": effort, "criticality": criticality}
    for name, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
            raise CaseLifecycleError("priority_input_invalid")
    tasks = deepcopy(case.get("tasks", []))
    if not isinstance(tasks, list) or any(not isinstance(item, Mapping) for item in tasks):
        raise CaseLifecycleError("tasks_invalid")
    selected = next((item for item in tasks if item.get("task_id") == task_id), None)
    if selected is None:
        raise CaseLifecycleError("task_not_found")
    score = round(impact * 3 + urgency * 2 + confidence + criticality * 4 - cost - effort, 4)
    selected["priority"] = int(round(score * 100))
    selected["priority_score"] = score
    selected["priority_inputs"] = values
    result = deepcopy(dict(case))
    result["tasks"] = tasks
    result["version"] = expected_version + 1
    result["events"] = [*deepcopy(case.get("events", [])), _event("TaskPrioritized", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    task_id=task_id, score=score, inputs=values)]
    return result


def record_case_recurrence(case: Mapping[str, Any], *, recurrence_key: str, reason: str,
                           evidence_refs: Sequence[str], expected_version: int,
                           actor_id: str, correlation_id: str,
                           strict_evidence: bool = False) -> dict[str, Any]:
    """Record a recurrence once; never auto-reopens or dispatches a correction."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    recurrence_key = _text(recurrence_key, "recurrence_key_required")
    reason = _text(reason, "recurrence_reason_required")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")
    refs = _strings(evidence_refs, "evidence_refs_invalid")
    if not refs:
        raise CaseLifecycleError("recurrence_evidence_required")
    strict = _strict_evidence_flag(strict_evidence)
    recurrences = deepcopy(case.get("recurrences", []))
    if not isinstance(recurrences, list) or any(not isinstance(item, Mapping) for item in recurrences):
        raise CaseLifecycleError("recurrences_invalid")
    existing = next((item for item in recurrences if item.get("recurrence_key") == recurrence_key), None)
    if existing is not None:
        existing_refs = _strings(existing.get("evidence_refs", []), "evidence_refs_invalid")
        if existing_refs != refs:
            raise CaseLifecycleError("recurrence_payload_conflict")
        result = deepcopy(dict(case))
        result["deduplicated_recurrence"] = True
        result["duplicate_recurrence_of"] = existing.get("recurrence_id")
        result["evidence_validation"] = "strict" if strict else "legacy"
        return result
    if strict:
        validate_case_evidence_refs(case, refs)
    _ensure_usable_evidence(case, refs)
    recurrence_id = f"recurrence:{case.get('case_id')}:{recurrence_key}"
    recurrences.append({"recurrence_id": recurrence_id, "recurrence_key": recurrence_key,
                        "reason": reason, "evidence_refs": refs, "status": "open",
                        "case_status_unchanged": True})
    result = deepcopy(dict(case))
    result["recurrences"] = recurrences
    result["version"] = expected_version + 1
    result["deduplicated_recurrence"] = False
    result["evidence_validation"] = "strict" if strict else "legacy"
    result["events"] = [*deepcopy(case.get("events", [])), _event("CaseRecurrenceRecorded", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    recurrence_id=recurrence_id, evidence_refs=refs)]
    return result


def prepare_recurrence_follow_up(case: Mapping[str, Any], *, recurrence_key: str,
                                 owner_id: str, next_action: str, expected_version: int,
                                 actor_id: str, correlation_id: str,
                                 strict_evidence: bool = False) -> dict[str, Any]:
    """Prepare a follow-up envelope; does not reopen the case or create work."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    recurrence_key = _text(recurrence_key, "recurrence_key_required")
    owner_id = _text(owner_id, "follow_up_owner_required")
    next_action = _text(next_action, "follow_up_action_required")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")
    recurrences = deepcopy(case.get("recurrences", []))
    if not isinstance(recurrences, list):
        raise CaseLifecycleError("recurrences_invalid")
    recurrence = next((item for item in recurrences if isinstance(item, Mapping) and item.get("recurrence_key") == recurrence_key), None)
    if recurrence is None:
        raise CaseLifecycleError("recurrence_not_found")
    strict = _strict_evidence_flag(strict_evidence)
    if recurrence.get("follow_up") is not None:
        if strict:
            existing_follow_up = recurrence["follow_up"]
            if (existing_follow_up.get("owner_id") != owner_id
                    or existing_follow_up.get("next_action") != next_action):
                raise CaseLifecycleError("recurrence_follow_up_payload_conflict")
        result = deepcopy(dict(case))
        result["deduplicated_follow_up"] = True
        result["evidence_validation"] = "strict" if strict else "legacy"
        return result
    if strict:
        evidence_check = validate_case_evidence_refs(case, recurrence.get("evidence_refs", []))
        if evidence_check["status"] != "usable":
            raise CaseLifecycleError("recurrence_evidence_required")
    recurrence["follow_up"] = {"owner_id": owner_id, "next_action": next_action, "status": "planned",
                                "case_reopened": False}
    result = deepcopy(dict(case))
    result["recurrences"] = recurrences
    result["version"] = expected_version + 1
    result["deduplicated_follow_up"] = False
    result["evidence_validation"] = "strict" if strict else "legacy"
    result["events"] = [*deepcopy(case.get("events", [])), _event("RecurrenceFollowUpPrepared", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    recurrence_key=recurrence_key, owner_id=owner_id,
                                                                    next_action=next_action)]
    return result


def paginate_case_timeline(case: Mapping[str, Any], *, cursor: int = 0, limit: int = 25,
                           strict_evidence: bool = False) -> dict[str, Any]:
    """Return deterministic local events with a bounded cursor page.

    Strict readback validates every event's evidence references before slicing
    the page, so a caller cannot hide an unusable source by choosing another
    cursor. Legacy reads preserve the original event projection.
    """
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    case_id = _text(case.get("case_id", case.get("id")), "case_id_required")
    scope = _context(case.get("context"))
    if isinstance(cursor, bool) or not isinstance(cursor, int) or cursor < 0:
        raise CaseLifecycleError("timeline_cursor_invalid")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise CaseLifecycleError("timeline_limit_invalid")
    strict = _strict_evidence_flag(strict_evidence)
    events = case.get("events", [])
    if not isinstance(events, list) or any(not isinstance(item, Mapping) for item in events):
        raise CaseLifecycleError("timeline_events_invalid")
    if strict:
        for event in events:
            validate_case_evidence_refs(case, event.get("evidence_refs", []))
    total = len(events)
    page = []
    for index, event in enumerate(events[cursor:cursor + limit], start=cursor + 1):
        item = deepcopy(dict(event))
        item["sequence"] = index
        page.append(item)
    next_cursor = cursor + limit if cursor + limit < total else None
    return {"case_id": case_id, "context": scope, "items": page, "cursor": cursor,
            "next_cursor": next_cursor, "total": total, "coverage": "local_events",
            "missing_data": [] if total else ["timeline_events"],
            "evidence_validation": "strict" if strict else "legacy",
            "external_mutation": "not_executed"}


def prepare_case_dispatch(case: Mapping[str, Any], *, correlation_id: str,
                          strict_evidence: bool = False) -> dict[str, Any]:
    """Project a deterministic local dispatch plan without invoking any task."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    case_id = _text(case.get("case_id", case.get("id")), "case_id_required")
    scope = _context(case.get("context"))
    correlation_id = _text(correlation_id, "correlation_id_required")
    strict = _strict_evidence_flag(strict_evidence)
    if case.get("status") in _TERMINAL:
        return {"status": "terminal", "case_id": case_id, "context": scope,
                "dispatchable_task_ids": [], "blocked_task_ids": [], "blocked": [],
                "missing_data": [], "correlation_id": correlation_id,
                "evidence_validation": "strict" if strict else "legacy",
                "authorization_required": False, "external_mutation": "not_executed"}
    tasks = case.get("tasks", [])
    if not isinstance(tasks, list) or any(not isinstance(item, Mapping) for item in tasks):
        raise CaseLifecycleError("tasks_invalid")
    if not tasks:
        return {"status": "waiting_data", "case_id": case_id, "context": scope,
                "dispatchable_task_ids": [], "blocked_task_ids": [], "missing_data": ["tasks"],
                "evidence_validation": "strict" if strict else "legacy",
                "correlation_id": correlation_id, "external_mutation": "not_executed"}
    if strict:
        for task in tasks:
            completion_refs = _strings(task.get("completion_evidence_refs", []), "evidence_refs_invalid")
            verification_refs = _strings(task.get("verification_evidence_refs", []), "evidence_refs_invalid")
            validate_case_evidence_refs(case, completion_refs)
            validate_case_evidence_refs(case, verification_refs)
            if task.get("status") == "completed" and task.get("verified") is True and not verification_refs:
                raise CaseLifecycleError("verification_evidence_required")
    graph = _task_graph(tasks)
    by_id = {str(item["task_id"]): item for item in tasks}
    ready: list[str] = []
    blocked: list[dict[str, Any]] = []
    for task in tasks:
        task_id = str(task["task_id"])
        status = task.get("status")
        if status in {"completed", "cancelled", "in_progress"}:
            continue
        dependencies = sorted(graph[task_id])
        pending = [dependency for dependency in dependencies if by_id[dependency].get("status") != "completed"]
        verification_pending = [dependency for dependency in dependencies
                                if by_id[dependency].get("status") == "completed"
                                and by_id[dependency].get("verified") is not True]
        if status == "ready" and not pending and not verification_pending:
            ready.append(task_id)
        else:
            blocked.append({"task_id": task_id, "status": status, "pending_dependencies": pending,
                            "pending_verification": verification_pending,
                            "reason": ("dependency_pending" if pending else
                                       "dependency_verification_pending" if verification_pending else
                                       "task_not_ready")})
    if ready:
        plan_status = "ready"
    elif blocked:
        plan_status = "blocked"
    elif any(item.get("status") in {"in_progress", "waiting_information"} for item in tasks):
        plan_status = "waiting_verification"
    elif any(item.get("status") == "completed" and item.get("verified") is not True for item in tasks):
        plan_status = "waiting_verification"
    else:
        plan_status = "completed"
    return {"status": plan_status, "case_id": case_id, "context": scope,
            "dispatchable_task_ids": ready, "blocked_task_ids": [item["task_id"] for item in blocked],
            "blocked": blocked, "missing_data": [], "correlation_id": correlation_id,
            "evidence_validation": "strict" if strict else "legacy",
            "authorization_required": True, "external_mutation": "not_executed"}


def record_finding(case: Mapping[str, Any], *, hypothesis_id: str, classification: str,
                   explanation: str, evidence_refs: Sequence[str], correlation_id: str,
                   actor_id: str, expected_version: int | None = None,
                   strict_evidence: bool = False) -> dict[str, Any]:
    """Record a supported or discarded hypothesis; unsupported confirmation fails closed."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    if case.get("status") in _TERMINAL:
        raise CaseLifecycleError("case_terminal")
    _check_optional_version(case, expected_version)
    hypothesis_id = _text(hypothesis_id, "hypothesis_id_required")
    explanation = _text(explanation, "finding_explanation_required")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    if classification not in {"confirmed", "discarded", "hypothesis", "unavailable"}:
        raise CaseLifecycleError("finding_classification_invalid")
    refs = _strings(evidence_refs, "evidence_refs_invalid")
    strict = _strict_evidence_flag(strict_evidence)
    if strict:
        validate_case_evidence_refs(case, refs, hypothesis_id=hypothesis_id)
    _ensure_usable_evidence(case, refs)
    if classification == "confirmed" and not refs:
        raise CaseLifecycleError("confirmation_evidence_required")
    hypotheses = deepcopy(case.get("hypotheses", []))
    if not isinstance(hypotheses, list):
        raise CaseLifecycleError("hypotheses_invalid")
    selected = next((item for item in hypotheses if isinstance(item, Mapping) and item.get("id") == hypothesis_id), None)
    if selected is None:
        raise CaseLifecycleError("hypothesis_not_found")
    selected.update({"classification": classification, "explanation": explanation, "evidence_refs": refs})
    result = deepcopy(dict(case))
    result["hypotheses"] = hypotheses
    result["version"] = int(case.get("version", 0)) + 1
    result["events"] = [*deepcopy(case.get("events", [])), _event("FindingRecorded", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    hypothesis_id=hypothesis_id,
                                                                    classification=classification, evidence_refs=refs)]
    result["evidence_validation"] = "strict" if strict else "legacy"
    return result


def link_case_evidence(case: Mapping[str, Any], *, hypothesis_id: str, evidence: Mapping[str, Any],
                       correlation_id: str, actor_id: str, expected_version: int | None = None) -> dict[str, Any]:
    """Link source metadata to a hypothesis without treating quarantine as proof."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    scope = _context(case.get("context"))
    _check_optional_version(case, expected_version)
    hypothesis_id = _text(hypothesis_id, "hypothesis_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    actor_id = _text(actor_id, "actor_id_required")
    if not isinstance(evidence, Mapping):
        raise CaseLifecycleError("evidence_required")
    evidence_id = _text(evidence.get("evidence_id", evidence.get("id")), "evidence_id_required")
    source_type = _text(evidence.get("source_type"), "evidence_source_type_required")
    source_ref = _text(evidence.get("source_ref"), "evidence_source_ref_required")
    observed_at = _text(evidence.get("observed_at"), "evidence_observed_at_required")
    collected_at = evidence.get("collected_at")
    if collected_at is not None:
        collected_at = _text(collected_at, "evidence_collected_at_invalid")
    status = evidence.get("status", "active")
    if status not in _EVIDENCE_STATES:
        raise CaseLifecycleError("evidence_status_invalid")
    linked_scope: dict[str, str] = {}
    for key in _CONTEXT_KEYS:
        value = evidence.get(key)
        if value is not None:
            value = _text(value, f"evidence_{key}_invalid")
            if value != scope[key]:
                raise CaseLifecycleError("evidence_scope_denied")
            linked_scope[key] = value
    period = evidence.get("period")
    if period is not None and not isinstance(period, Mapping):
        raise CaseLifecycleError("evidence_period_invalid")
    hypotheses = case.get("hypotheses", [])
    if not isinstance(hypotheses, list) or not any(isinstance(item, Mapping) and item.get("id") == hypothesis_id for item in hypotheses):
        raise CaseLifecycleError("hypothesis_not_found")
    links = deepcopy(case.get("evidence_links", []))
    if not isinstance(links, list) or any(isinstance(item, Mapping) and item.get("evidence_id") == evidence_id for item in links):
        raise CaseLifecycleError("evidence_duplicate")
    link = {"evidence_id": evidence_id, "hypothesis_id": hypothesis_id, "source_type": source_type,
            "source_ref": source_ref, "observed_at": observed_at, "collected_at": collected_at,
            "period": deepcopy(period), "status": status,
            "usable": status in {"active", "validated"}}
    link.update(linked_scope)
    result = deepcopy(dict(case))
    result["evidence_links"] = [*links, link]
    result["version"] = int(case.get("version", 0)) + 1
    result["events"] = [*deepcopy(case.get("events", [])), _event("EvidenceLinked", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    hypothesis_id=hypothesis_id, evidence_id=evidence_id,
                                                                    status=status)]
    if not link["usable"]:
        result["missing_data"] = [*dict.fromkeys([*result.get("missing_data", []), f"evidence:{evidence_id}:validation"])]
    return result


def transition_case(case: Mapping[str, Any], *, target_status: str, expected_version: int,
                    actor_id: str, correlation_id: str, reason: str | None = None,
                    evidence_refs: Sequence[str] = (), resolution_summary: str | None = None,
                    strict_evidence: bool = False) -> dict[str, Any]:
    """Apply one guarded transition; completion requires verification evidence."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    current = _text(case.get("status"), "case_status_required")
    if target_status not in _ALLOWED.get(current, set()):
        raise CaseLifecycleError("invalid_transition")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    refs = _strings(evidence_refs, "evidence_refs_invalid")
    strict = _strict_evidence_flag(strict_evidence)
    if strict:
        validate_case_evidence_refs(case, refs)
    _ensure_usable_evidence(case, refs)
    reason_text = reason.strip() if isinstance(reason, str) and reason.strip() else None
    if target_status in {"blocked", "cancelled", "execution_failed"} and not reason_text:
        raise CaseLifecycleError("transition_reason_required")
    if target_status == "completed" and not refs:
        raise CaseLifecycleError("missing_completion_evidence")
    if target_status == "completed":
        resolution_summary = _text(resolution_summary, "resolution_summary_required")
    result = deepcopy(dict(case))
    result["status"] = target_status
    result["verified"] = target_status == "completed"
    result["version"] = expected_version + 1
    if target_status == "completed":
        result["resolution"] = {"summary": resolution_summary, "evidence_refs": refs,
                                 "verified": True, "version": result["version"]}
    result["events"] = [*deepcopy(case.get("events", [])), _event("CaseTransitioned", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    from_status=current, to_status=target_status,
                                                                    reason=reason_text, evidence_refs=refs)]
    result["evidence_validation"] = "strict" if strict else "legacy"
    return result


def close_case(case: Mapping[str, Any], *, expected_version: int, actor_id: str,
               correlation_id: str, resolution_summary: str,
               evidence_refs: Sequence[str], strict_evidence: bool = False) -> dict[str, Any]:
    """Close only a case in verification, with a criterion and evidence."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    if case.get("status") != "verification":
        raise CaseLifecycleError("close_requires_verification")
    summary = _text(resolution_summary, "resolution_summary_required")
    tasks = case.get("tasks", [])
    if not isinstance(tasks, list) or any(not isinstance(task, Mapping) for task in tasks):
        raise CaseLifecycleError("tasks_invalid")
    if any(task.get("status") != "completed" or task.get("verified") is not True for task in tasks):
        raise CaseLifecycleError("tasks_pending")
    result = transition_case(case, target_status="completed", expected_version=expected_version,
                             actor_id=actor_id, correlation_id=correlation_id,
                             reason="verification_complete", evidence_refs=evidence_refs,
                             resolution_summary=summary, strict_evidence=strict_evidence)
    result["events"].append(_event("CaseClosed", correlation_id=correlation_id, actor_id=actor_id,
                                    case_id=case.get("case_id"), evidence_refs=list(result["resolution"]["evidence_refs"])))
    return result


def reopen_case(case: Mapping[str, Any], *, expected_version: int, actor_id: str,
                correlation_id: str, reason: str, evidence_refs: Sequence[str],
                strict_evidence: bool = False) -> dict[str, Any]:
    """Reopen a resolved case on a documented recurrence, retaining resolution history."""
    if not isinstance(case, Mapping):
        raise CaseLifecycleError("case_required")
    _context(case.get("context"))
    if case.get("status") != "completed":
        raise CaseLifecycleError("reopen_requires_completed")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise CaseLifecycleError("case_version_invalid")
    if case.get("version") != expected_version:
        raise CaseLifecycleError("concurrent_update")
    actor_id = _text(actor_id, "actor_id_required")
    correlation_id = _text(correlation_id, "correlation_id_required")
    reason = _text(reason, "reopen_reason_required")
    refs = _strings(evidence_refs, "evidence_refs_invalid")
    strict = _strict_evidence_flag(strict_evidence)
    if strict:
        validate_case_evidence_refs(case, refs)
    _ensure_usable_evidence(case, refs)
    if not refs:
        raise CaseLifecycleError("reopen_evidence_required")
    result = deepcopy(dict(case))
    result["status"] = "investigating"
    result["verified"] = False
    result["version"] = expected_version + 1
    result["reopened_from"] = expected_version
    result["recurrence"] = {"reason": reason, "evidence_refs": refs}
    result["evidence_validation"] = "strict" if strict else "legacy"
    result["events"] = [*deepcopy(case.get("events", [])), _event("CaseReopened", correlation_id=correlation_id,
                                                                    actor_id=actor_id, case_id=case.get("case_id"),
                                                                    reason=reason, evidence_refs=refs)]
    return result


__all__ = ["CaseLifecycleError", "open_case", "add_case_task", "update_case_task", "verify_case_task", "prioritize_case_task",
           "record_case_recurrence", "prepare_recurrence_follow_up", "paginate_case_timeline", "prepare_case_dispatch",
           "record_finding", "link_case_evidence", "validate_case_evidence_refs",
           "transition_case", "close_case", "reopen_case"]
