"""Read-only account health and compliance assessment (SPEC-27)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .security import Redactor


class AccountHealthError(ValueError):
    """Stable local contract error; no support message is sent."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


CLASSIFICATIONS = {"confirmed", "hypothesis", "unavailable"}
SEVERITIES = {"critical", "high", "normal"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AccountHealthError(code)
    return value.strip()


def _refs(value: Any, code: str = "evidence_refs_invalid") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise AccountHealthError(code)
    return list(dict.fromkeys(ref for ref in value if isinstance(ref, str) and ref.strip()))


def assess_account_health(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Inventory supplied account facts without declaring health from absence."""
    if not isinstance(facts, Mapping):
        raise AccountHealthError("facts_must_be_object")
    account_id = _text(facts.get("account_id"), "account_id_required")
    marketplace_id = _text(facts.get("marketplace_id"), "marketplace_id_required")
    observed_at = _text(facts.get("observed_at"), "observed_at_required")
    missing: list[str] = []
    findings: list[dict[str, Any]] = []
    access = facts.get("access")
    if access is not True:
        missing.append("account_notices_access")
    raw_notices = facts.get("notices")
    if raw_notices is None:
        missing.append("notices")
        raw_notices = []
    elif not isinstance(raw_notices, list):
        raise AccountHealthError("notices_must_be_list")

    rules = facts.get("rules", [])
    if not isinstance(rules, list):
        raise AccountHealthError("rules_must_be_list")
    rule_map: dict[str, Mapping[str, Any]] = {}
    for rule in rules:
        if not isinstance(rule, Mapping):
            raise AccountHealthError("rule_must_be_object")
        rule_id = _text(rule.get("id"), "rule_id_required")
        rule_map[rule_id] = rule

    documents = facts.get("documents", {})
    if not isinstance(documents, Mapping):
        raise AccountHealthError("documents_must_be_object")

    for index, raw in enumerate(raw_notices):
        if not isinstance(raw, Mapping):
            raise AccountHealthError("notice_must_be_object")
        notice_id = str(raw.get("id", index))
        classification = raw.get("classification", "unavailable")
        if classification not in CLASSIFICATIONS:
            raise AccountHealthError("notice_classification_invalid")
        severity = raw.get("severity", "normal")
        if severity not in SEVERITIES:
            raise AccountHealthError("notice_severity_invalid")
        source = raw.get("source")
        notice_observed_at = raw.get("observed_at")
        scope = raw.get("scope")
        if not isinstance(source, str) or not source.strip():
            missing.append(f"notice_source:{notice_id}")
        if not isinstance(notice_observed_at, str) or not notice_observed_at.strip():
            missing.append(f"notice_observed_at:{notice_id}")
        if not isinstance(scope, str) or not scope.strip():
            missing.append(f"notice_scope:{notice_id}")
        evidence_refs = _refs(raw.get("evidence_refs"))
        rule_refs = _refs(raw.get("rule_refs"), "rule_refs_invalid")
        required_documents = raw.get("required_documents", [])
        if not isinstance(required_documents, list) or any(not isinstance(doc, str) or not doc.strip() for doc in required_documents):
            raise AccountHealthError("required_documents_invalid")
        missing_documents = [doc for doc in required_documents
                             if not isinstance(documents.get(doc), str) or documents.get(doc) not in {"received", "validated"}]
        if missing_documents:
            missing.extend(f"document:{doc}" for doc in missing_documents)
        rule_pending = []
        for rule_ref in rule_refs:
            rule = rule_map.get(rule_ref)
            if rule is None or rule.get("applicability") not in {"confirmed", "applicable"}:
                rule_pending.append(rule_ref)
        if rule_pending:
            missing.extend(f"rule:{ref}" for ref in rule_pending)
        next_action = raw.get("next_action")
        completion = raw.get("completion")
        if classification == "confirmed" and (not isinstance(next_action, str) or not next_action.strip()):
            missing.append(f"next_action:{notice_id}")
        if classification == "confirmed" and (not isinstance(completion, str) or not completion.strip()):
            missing.append(f"completion:{notice_id}")
        final_classification = "unavailable" if missing_documents or rule_pending else classification
        findings.append({
            "id": notice_id,
            "type": raw.get("type", "account"),
            "classification": final_classification,
            "severity": severity,
            "summary": Redactor.text(str(raw.get("text", "Unclassified account notice."))),
            "source": source,
            "observed_at": notice_observed_at,
            "scope": scope,
            "evidence_refs": evidence_refs,
            "rule_refs": rule_refs,
            "required_documents": required_documents,
            "missing_documents": missing_documents,
            "next_action": next_action if isinstance(next_action, str) else None,
            "completion": completion if isinstance(completion, str) else None,
            "send_status": "not_sent",
        })

    support_requested = facts.get("support_draft_requested") is True
    support_draft = None
    if support_requested:
        support_draft = {
            "subject": Redactor.text(str(facts.get("support_subject", "Account review"))),
            "body": Redactor.text(str(facts.get("support_body", ""))),
            "send_status": "not_sent",
            "authorization_required": True,
        }
    coverage = "unavailable" if access is not True or facts.get("notices") is None else "observed"
    status = "waiting_data" if missing else ("completed" if raw_notices else "observed_empty")
    return {
        "status": status,
        "health_status": "unknown" if access is not True or not raw_notices else "notices_observed",
        "coverage": coverage,
        "account_id": account_id,
        "marketplace_id": marketplace_id,
        "observed_at": observed_at,
        "findings": findings,
        "missing_data": list(dict.fromkeys(missing)),
        "support_draft": support_draft,
        "authorization_required": bool(support_draft or findings),
    }


def verify_resolution(before: Mapping[str, Any], after: Mapping[str, Any], *,
                      evidence_refs: list[str] | tuple[str, ...], observed_at: str) -> dict[str, Any]:
    """Compare an observed later state; submission alone is not resolution."""
    if not isinstance(before, Mapping) or not isinstance(after, Mapping):
        raise AccountHealthError("resolution_states_required")
    observed_at = _text(observed_at, "resolution_observed_at_required")
    refs = _refs(evidence_refs)
    before_state = before.get("status")
    after_state = after.get("status")
    if after_state in {"resolved", "regularized", "closed"} and refs:
        return {"status": "resolved", "observed_at": observed_at, "evidence_refs": refs,
                "verification": "later account state confirms regularization", "send_status": "not_sent"}
    if after_state in {"submitted", "processing", "pending"} or before_state != after_state:
        return {"status": "verifying", "observed_at": observed_at, "evidence_refs": refs,
                "verification": "response or later state is still required", "send_status": "not_sent"}
    return {"status": "unresolved", "observed_at": observed_at, "evidence_refs": refs,
            "verification": "no confirming change observed", "send_status": "not_sent"}


__all__ = ["AccountHealthError", "assess_account_health", "verify_resolution"]
