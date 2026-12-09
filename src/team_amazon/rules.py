"""Contextual knowledge/rule contracts for SPEC-37.

Rules are evidence-bearing data.  This module can validate and retrieve them,
but never turns text into permissions, tool calls, or external execution.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from datetime import datetime
from typing import Any


class RuleError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_SOURCE_KINDS = {"official", "business", "inference"}
_STATUSES = {"draft", "reviewed", "stale", "conflicting", "retired"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RuleError(code)
    return value.strip()


def _refs(value: Any, code: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise RuleError(code)
    items = [item.strip() for item in value if isinstance(item, str) and item.strip()]
    if len(items) != len(value):
        raise RuleError(code)
    return list(dict.fromkeys(items))


def _scope(value: Any) -> dict[str, list[str]]:
    if value is None:
        value = {}
    if not isinstance(value, Mapping):
        raise RuleError("rule_scope_invalid")
    result: dict[str, list[str]] = {}
    for key in ("marketplace_ids", "categories", "programs"):
        result[key] = _refs(value.get(key), f"{key}_invalid")
    return result


def _timestamp(value: Any) -> str:
    text = _text(value, "consulted_at_required")
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise RuleError("consulted_at_invalid") from None
    return text


def register_rule(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize a rule and leave unsupported/missing source material draft."""
    if not isinstance(raw, Mapping):
        raise RuleError("rule_required")
    rule_id = _text(raw.get("rule_id"), "rule_id_required")
    version = _text(raw.get("version", "v1"), "rule_version_required")
    source_ref = raw.get("source_ref")
    source_ref = source_ref.strip() if isinstance(source_ref, str) and source_ref.strip() else None
    source_kind = raw.get("source_kind", "inference")
    if source_kind not in _SOURCE_KINDS:
        raise RuleError("source_kind_invalid")
    consulted_at = _timestamp(raw.get("consulted_at"))
    scope = _scope(raw.get("scope"))
    summary = _text(raw.get("summary"), "summary_required")
    support_refs = _refs(raw.get("support_refs"), "support_refs_invalid")
    requested_status = raw.get("status", "draft")
    if requested_status not in _STATUSES:
        raise RuleError("rule_status_invalid")
    missing = []
    if source_ref is None:
        missing.append("source_ref")
    if not support_refs:
        missing.append("support_refs")
    # Only source-backed, reviewed records are eligible for retrieval.
    status = requested_status
    if missing and requested_status == "reviewed":
        status = "draft"
    return {"rule_id": rule_id, "version": version, "source_ref": source_ref,
            "source_kind": source_kind, "consulted_at": consulted_at, "scope": scope,
            "status": status, "summary": summary, "support_refs": support_refs,
            "affected_decisions": _refs(raw.get("affected_decisions"), "affected_decisions_invalid"),
            "missing_data": missing, "execution_effect": False, "authorization_unchanged": True}


def _matches_scope(rule: Mapping[str, Any], context: Mapping[str, Any]) -> bool:
    scope = rule.get("scope", {})
    for key, context_key in (("marketplace_ids", "marketplace_id"), ("categories", "category"), ("programs", "program")):
        allowed = scope.get(key, [])
        expected = context.get(context_key)
        if allowed and expected not in allowed:
            return False
    return True


def validate_applicability(rule: Mapping[str, Any], *, context: Mapping[str, Any],
                           competing_rules: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Return applicability explicitly, including regional mismatch/conflict."""
    if not isinstance(rule, Mapping) or not isinstance(context, Mapping):
        raise RuleError("rule_context_required")
    candidate = deepcopy(dict(rule))
    if candidate.get("status") in {"retired", "stale"}:
        return {"status": "unavailable", "rule": candidate, "missing_data": [f"rule_{candidate['status']}"]}
    if not _matches_scope(candidate, context):
        return {"status": "conditioned", "rule": candidate, "missing_data": ["marketplace_or_category_scope"]}
    conflicts = []
    for other in competing_rules:
        if not isinstance(other, Mapping) or other.get("rule_id") == candidate.get("rule_id"):
            continue
        if _matches_scope(other, context) and other.get("summary") != candidate.get("summary"):
            conflicts.append(f"{other.get('rule_id')}:{other.get('version', 'unknown')}")
    if candidate.get("status") == "conflicting" or conflicts:
        return {"status": "conflicting", "rule": candidate,
                "conflict_refs": conflicts, "missing_data": ["rule_conflict_resolution"]}
    if candidate.get("status") != "reviewed" or candidate.get("source_ref") is None or not candidate.get("support_refs"):
        missing = list(candidate.get("missing_data", [])) or ["rule_review"]
        return {"status": "inconclusive", "rule": candidate, "missing_data": missing}
    return {"status": "applicable", "rule": candidate, "missing_data": [],
            "evidence_refs": list(candidate.get("support_refs", [])),
            "execution_effect": False, "authorization_unchanged": True}


def retrieve_rules(rules: Sequence[Mapping[str, Any]], *, context: Mapping[str, Any]) -> dict[str, Any]:
    """Retrieve only reviewed, source-backed rules for the requested context."""
    if not isinstance(rules, (list, tuple)) or not isinstance(context, Mapping):
        raise RuleError("rules_context_required")
    applicable: list[dict[str, Any]] = []
    blocked: list[str] = []
    for item in rules:
        if not isinstance(item, Mapping):
            raise RuleError("rule_invalid")
        decision = validate_applicability(item, context=context, competing_rules=rules)
        if decision["status"] == "applicable":
            applicable.append(decision["rule"])
        elif decision["status"] in {"conflicting", "conditioned", "inconclusive"}:
            blocked.append(str(item.get("rule_id", "unknown")))
    return {"status": "ready" if applicable and not blocked else "inconclusive",
            "rules": applicable, "blocked_rule_ids": list(dict.fromkeys(blocked)),
            "missing_data": ["rule_conflict_or_scope_review"] if blocked else ([] if applicable else ["applicable_rules"]),
            "evidence_refs": list(dict.fromkeys(ref for item in applicable for ref in item.get("support_refs", []))),
            "execution_effect": False, "authorization_unchanged": True}


def update_rule(previous: Mapping[str, Any], new: Mapping[str, Any], *, affected_decisions: Sequence[str] | None = None) -> dict[str, Any]:
    """Create a new version while retaining a reference to the historical one."""
    if not isinstance(previous, Mapping) or not isinstance(new, Mapping):
        raise RuleError("rule_versions_required")
    old = register_rule(previous)
    current = register_rule(new)
    if current["rule_id"] != old["rule_id"]:
        raise RuleError("rule_identity_mismatch")
    refs = _refs(affected_decisions, "affected_decisions_invalid") if affected_decisions is not None else current["affected_decisions"]
    current["supersedes"] = f"{old['rule_id']}:{old['version']}"
    current["affected_decisions"] = refs
    current["reassessment_required"] = bool(refs)
    current["historical_version"] = old
    return current


__all__ = ["RuleError", "register_rule", "validate_applicability", "retrieve_rules", "update_rule"]
