"""Deterministic specialist agents for SPEC-27..38.

Specialists consume imported/fixture records and return proposals only. They do
not call a remote service; missing facts are surfaced as ``missing_data``.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import replace
from datetime import datetime
from typing import Any, Mapping

from app.contracts import AgentResult, AgentSpec, EvidenceRef, Finding, Proposal, ensure_scope, utc_now

from .domain_support import (CONTRACT_VERSION, SEVERITY_ORDER, DomainInputError, StatementLedger, as_list, as_mapping,
                             classification, normalize_term, provenance, redact, refs, scope_conflict, severity,
                             stable_hash, text, unique)


def _ref(prefix: str, payload: Mapping[str, Any]) -> str:
    raw = repr(sorted((str(key), repr(value)) for key, value in payload.items())).encode()
    return f"{prefix}-{hashlib.sha1(raw).hexdigest()[:10]}"


class SpecialistAgent:
    specialty = "specialist"

    def __init__(self, *, version: str = "v1", mode: str = "assisted") -> None:
        self.version, self.mode = version, mode
        self.spec = AgentSpec(self.specialty, version, ("status", "findings", "evidence_refs", "proposals"))

    def analyze(self, payload: Mapping[str, Any]) -> AgentResult:
        try:
            scope = ensure_scope(payload)
        except ValueError as exc:
            return AgentResult("waiting_data", missing_data=[str(exc)], metadata={"mode": self.mode})
        return self._analyze(payload, scope)

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        raise NotImplementedError

    def _result(self, payload: Mapping[str, Any], findings: list[Finding], *, proposals: list[Proposal] | None = None,
                missing: list[str] | None = None, status: str = "completed", metadata: dict[str, Any] | None = None) -> AgentResult:
        refs = []
        for item in payload.get("evidence", ()):
            if isinstance(item, Mapping) and item.get("ref"):
                refs.append(EvidenceRef(str(item["ref"]), str(item.get("source", "assisted_import")), item.get("observed_at")))
        return AgentResult(status, findings=findings, evidence_refs=refs, proposals=proposals or [],
                           missing_data=missing or [], metadata={"mode": self.mode, "agent_version": self.version, **(metadata or {})})

    def _missing(self, payload: Mapping[str, Any], keys: tuple[str, ...]) -> list[str]:
        return [key for key in keys if payload.get(key) in (None, "", [])]


class DomainSpecialist(SpecialistAgent):
    """Specialist base for SPEC-27..30 with structured failure and scope guards.

    Every result carries the authorized scope, the contract version, the
    statement ledger and ``external_mutation: not_executed``.
    """

    def _base_metadata(self) -> dict[str, Any]:
        return {"mode": self.mode, "agent_version": self.version, "contract_version": CONTRACT_VERSION,
                "external_mutation": "not_executed"}

    def _failed(self, code: str, message: str, scope: Any = None) -> AgentResult:
        metadata = self._base_metadata()
        if scope is not None:
            metadata["scope"] = scope.to_dict()
        return AgentResult("failed", errors=[{"code": code, "message": message}], metadata=metadata)

    def analyze(self, payload: Mapping[str, Any]) -> AgentResult:
        if not isinstance(payload, Mapping):
            return self._failed("invalid_payload", "payload_must_be_mapping")
        try:
            scope = ensure_scope(payload)
        except ValueError as exc:
            return AgentResult("waiting_data", missing_data=[str(exc)], metadata=self._base_metadata())
        except (AttributeError, TypeError):
            return self._failed("invalid_scope", "scope_must_be_mapping")
        product_id = text(payload.get("product_id"))
        if product_id and not scope.includes(scope.account_id, scope.marketplace_id, product_id):
            return self._failed("product_scope_mismatch", "product_outside_authorized_scope", scope)
        marketplace_id = text(payload.get("marketplace_id"))
        if marketplace_id and marketplace_id != scope.marketplace_id:
            return self._failed("marketplace_scope_mismatch", "marketplace_outside_authorized_scope", scope)
        try:
            result = self._analyze(payload, scope)
        except DomainInputError as exc:
            return self._failed(exc.code, str(exc), scope)
        result.metadata.update({**self._base_metadata(), "scope": scope.to_dict(),
                                "product_id": product_id})
        return result

    def _finish(self, payload: Mapping[str, Any], findings: list[Finding], ledger: StatementLedger, *,
                proposals: list[Proposal], missing: list[str], metadata: dict[str, Any],
                status: str | None = None) -> AgentResult:
        missing = unique(missing)
        metadata["statements"] = ledger.to_dict(missing)
        return self._result(payload, findings, proposals=proposals, missing=missing,
                            status=status or ("waiting_data" if missing else "completed"), metadata=metadata)


_RESOLVED_STATES = {"resolved", "closed", "cleared", "reinstated"}


def _instant(value: Any) -> tuple[datetime | None, str | None]:
    """Parse an ISO-8601 instant; naive or malformed values are rejected with a reason."""
    raw = text(value)
    if not raw:
        return None, "missing"
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None, "invalid"
    if parsed.tzinfo is None:
        return None, "without_timezone"
    return parsed, None
_HEALTH_HANDOFF = {"catalog": "catalog", "attribute": "catalog", "listing": "catalog", "claim": "content",
                   "restriction": "programs_support", "account": "programs_support", "documentation": "programs_support"}


class AccountHealthAgent(DomainSpecialist):
    """SPEC-27: notice inventory, rule/document matrix, correction plan and verification."""

    specialty = "health"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        ledger = StatementLedger()
        findings: list[Finding] = []
        missing = self._missing(payload, ("observed_at",))
        notices, rejected, limitations = self._inventory(payload, scope, findings, ledger, missing)
        coverage = "observed"
        if payload.get("access") is False or not notices:
            findings.append(Finding("coverage-unknown", "No account notices were supplied; account health is not confirmed.", "unavailable"))
            missing.append("notices")
            coverage = "unavailable"
        elif any(item["missing_fields"] for item in notices):
            coverage = "partial"
        matrix, conflicts = self._rule_matrix(payload, scope, notices, findings, ledger, missing)
        plan, support = self._correction_plan(payload, notices, matrix, findings, ledger, missing)
        verification = self._verification(payload, scope, notices, findings, ledger)
        proposals: list[Proposal] = []
        if findings:
            proposals.append(Proposal(_ref("health", payload), "prepare_correction", tuple(plan), authorization_required=True,
                                      verification="recheck the same notice scope after authorized correction"))
        if support:
            proposals.append(Proposal(_ref("health-support", payload), "prepare_support_draft", (support,),
                                      authorization_required=True,
                                      verification="send only through a separate authorized action and record the response"))
        questions = [f"Notice {item['id']}: which real documents exist and who can validate them?"
                     for item in notices if any(row["notice_id"] == item["id"] and row["document_status"] != "available"
                                                for row in matrix)]
        if coverage == "unavailable":
            questions.append("Which notices appear in the account, since when and with which scope?")
        return self._finish(payload, findings, ledger, proposals=proposals, missing=missing, metadata={
            "notice_inventory": notices, "coverage": coverage, "health_claim": "not_asserted",
            "rejected_records": rejected, "limitations": limitations, "rule_document_matrix": matrix,
            "rule_conflicts": conflicts, "publication_blocked_refs": unique(ref for item in conflicts for ref in item["rule_refs"]),
            "correction_plan": plan, "support_draft": support, "verification": verification, "questions": questions,
        })

    def _inventory(self, payload: Mapping[str, Any], scope: Any, findings: list[Finding], ledger: StatementLedger,
                   missing: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
        inventory: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        limitations: list[str] = []
        for index, notice in enumerate(as_list(payload.get("notices"))):
            if not isinstance(notice, Mapping):
                rejected.append({"index": index, "reason": "invalid_record"})
                continue
            conflict = scope_conflict(notice, scope)
            if conflict:
                rejected.append({"index": index, "reason": conflict})
                continue
            notice_id = text(notice.get("id")) or f"notice-{index}"
            label = classification(notice.get("classification"))
            evidence = refs(notice.get("evidence_refs"))
            missing_fields = [key for key in ("source", "observed_at", "scope") if not text(notice.get(key))]
            missing.extend(f"notice:{notice_id}:{key}" for key in missing_fields)
            origin = provenance(notice)
            if origin == "unlabeled":
                limitations.append(f"notice:{notice_id}:provenance_unlabeled")
            item = {"id": notice_id, "source": notice.get("source"), "observed_at": notice.get("observed_at"),
                    "scope": notice.get("scope"), "account_id": scope.account_id, "marketplace_id": scope.marketplace_id,
                    "type": text(notice.get("type")) or "account", "state": text(notice.get("state")) or "open",
                    "classification": label, "severity": severity(notice.get("severity")),
                    "original_text": notice.get("text"), "provenance": origin, "evidence_refs": list(evidence),
                    "rule_refs": list(refs(notice.get("rule_refs"))),
                    "required_documents": [str(doc) for doc in as_list(notice.get("required_documents"))],
                    "next_action": text(notice.get("next_action")), "completion": text(notice.get("completion")),
                    "key": text(notice.get("key")) or f"{text(notice.get('type')) or 'account'}:{text(notice.get('text')) or notice_id}",
                    "missing_fields": missing_fields}
            inventory.append(item)
            findings.append(Finding(notice_id, str(notice.get("text") or "unclassified notice"), label, item["severity"], evidence))
            statement = f"Notice {notice_id} observed in {item['source'] or 'unknown source'}."
            if label == "confirmed" and not missing_fields:
                ledger.fact(statement, source_refs=evidence, provenance=origin)
            else:
                ledger.hypothesis(statement, source_refs=evidence, provenance=origin)
        return inventory, rejected, limitations

    def _rule_matrix(self, payload: Mapping[str, Any], scope: Any, notices: list[dict[str, Any]], findings: list[Finding],
                     ledger: StatementLedger, missing: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        rules = [rule for rule in as_list(payload.get("rules")) if isinstance(rule, Mapping) and text(rule.get("ref"))]
        documents = {}
        for doc in as_list(payload.get("documents")):
            if isinstance(doc, Mapping) and text(doc.get("kind")):
                documents[str(doc["kind"])] = "inaccessible" if doc.get("accessible") is False else "available"
        matrix: list[dict[str, Any]] = []
        conflicts: list[dict[str, Any]] = []
        for notice in notices:
            related = [rule for rule in rules if rule["ref"] in notice["rule_refs"]
                       or notice["type"] in [str(kind) for kind in as_list(rule.get("notice_types"))]]
            for doc in notice["required_documents"]:
                matrix.append(self._matrix_row(notice, None, "notice", None, doc, notice["source"], documents, missing))
            applied_refs = []
            for rule in related:
                marketplaces = [str(item) for item in as_list(rule.get("marketplace_ids"))] or (
                    [str(rule["marketplace_id"])] if rule.get("marketplace_id") else [])
                if not marketplaces:
                    applicability, reason = "to_validate", "marketplace_unknown"
                elif scope.marketplace_id not in marketplaces:
                    applicability, reason = "to_validate", "other_marketplace_reference"
                elif not text(rule.get("source")) or not text(rule.get("consulted_at")):
                    applicability, reason = "to_validate", "rule_source_or_date_missing"
                else:
                    applicability, reason = "applicable", None
                    applied_refs.append(str(rule["ref"]))
                if applicability == "to_validate":
                    missing.append(f"rule_applicability:{rule['ref']}")
                    ledger.hypothesis(f"Rule {rule['ref']} may apply to notice {notice['id']}; applicability is pending.",
                                      source_refs=[str(rule["ref"])], reason=reason)
                else:
                    ledger.fact(f"Rule {rule['ref']} applies to notice {notice['id']} in {scope.marketplace_id}.",
                                source_refs=[str(rule["ref"])], effective_at=rule.get("effective_at"))
                for doc in as_list(rule.get("required_documents")):
                    matrix.append(self._matrix_row(notice, rule, applicability, reason, str(doc), rule.get("source"),
                                                   documents, missing))
            for rule in related:
                if str(rule["ref"]) not in applied_refs:
                    continue
                for other in refs(rule.get("conflicting_rule_refs")):
                    if other in applied_refs and not any(set(item["rule_refs"]) == {str(rule["ref"]), other} for item in conflicts):
                        conflicts.append({"notice_id": notice["id"], "rule_refs": sorted([str(rule["ref"]), other]),
                                          "status": "pending_resolution"})
                        missing.append(f"rule_conflict:{notice['id']}")
                        findings.append(Finding(f"rule-conflict-{notice['id']}", "Applicable rules conflict; affected publication stays blocked.",
                                                "unavailable", "high", tuple(sorted([str(rule["ref"]), other]))))
        return matrix, conflicts

    @staticmethod
    def _matrix_row(notice: Mapping[str, Any], rule: Mapping[str, Any] | None, applicability: str, reason: str | None,
                    document: str, source: Any, documents: Mapping[str, str], missing: list[str]) -> dict[str, Any]:
        status = documents.get(document, "missing")
        if applicability in ("notice", "applicable") and status != "available":
            missing.append(f"document:{notice['id']}:{document}")
        return {"notice_id": notice["id"], "rule_ref": rule.get("ref") if rule else None,
                "applicability": "applicable" if applicability == "notice" else applicability, "reason": reason,
                "document": document, "document_source": source, "document_status": status,
                "requirement": "required" if applicability in ("notice", "applicable") else "to_validate"}

    def _correction_plan(self, payload: Mapping[str, Any], notices: list[dict[str, Any]], matrix: list[dict[str, Any]],
                         findings: list[Finding], ledger: StatementLedger,
                         missing: list[str]) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
        owners = as_mapping(payload.get("owners"))
        plan = []
        for notice in sorted(notices, key=lambda item: (SEVERITY_ORDER[item["severity"]], item["id"])):
            if notice["classification"] != "confirmed" or notice["state"] in _RESOLVED_STATES:
                continue
            owner = text(owners.get(notice["id"])) or text(payload.get("owner"))
            if not owner:
                missing.append(f"owner:{notice['id']}")
            if not notice["next_action"]:
                missing.append(f"next_action:{notice['id']}")
            documents = unique(row["document"] for row in matrix
                               if row["notice_id"] == notice["id"] and row["requirement"] == "required")
            task = {"notice_id": notice["id"], "severity": notice["severity"], "owner": owner,
                    "next_action": notice["next_action"], "documents": documents,
                    "handoff": _HEALTH_HANDOFF.get(notice["type"], "programs_support"),
                    "completion": notice["completion"] or f"a later observation of notice {notice['id']} shows a resolved state with source and date",
                    "authorization_required": True, "external_mutation": "not_executed"}
            plan.append(task)
            ledger.recommend(f"Treat notice {notice['id']} via {task['handoff']}.", source_refs=notice["evidence_refs"])
            ledger.action("prepare_correction", notice_id=notice["id"])
        request = as_mapping(payload.get("support_request"))
        if not request:
            return plan, None
        authorization_ref = text(request.get("authorization_ref"))
        support = {"notice_id": request.get("notice_id"), "body": request.get("body"), "status": "draft",
                   "send_status": "not_sent", "authorization_required": True, "authorization_ref": authorization_ref,
                   "external_mutation": "not_executed"}
        if request.get("send_requested") and not authorization_ref:
            missing.append("support_send_authorization")
            findings.append(Finding("support-send-not-authorized", "Sending was requested without authorization; only a draft is delivered.",
                                    "confirmed", "high"))
        ledger.action("send_support_message", notice_id=request.get("notice_id"), authorization_ref=authorization_ref)
        return plan, support

    def _verification(self, payload: Mapping[str, Any], scope: Any, notices: list[dict[str, Any]], findings: list[Finding],
                      ledger: StatementLedger) -> dict[str, Any]:
        later = as_mapping(payload.get("later_state"))
        later_conflict = scope_conflict(later, scope) if later else None
        # Only entries of the same account/marketplace can speak for a notice;
        # the same id in another scope is a different notice.
        later_items = {} if later_conflict else {
            text(item.get("id")): item for item in as_list(later.get("notices"))
            if isinstance(item, Mapping) and not scope_conflict(item, scope)}
        later_source = text(later.get("source"))
        later_at, later_at_error = _instant(later.get("observed_at"))
        pending_submissions = {text(item.get("notice_id")) for item in as_list(payload.get("submissions"))
                               if isinstance(item, Mapping) and item.get("response") in (None, "")}
        history = [item for item in as_list(payload.get("history")) if isinstance(item, Mapping)]
        outcomes = []
        for notice in notices:
            entry = later_items.get(notice["id"])
            state = text(entry.get("state")) if entry else None
            blockers = []
            if entry and state in _RESOLVED_STATES:
                notice_at, notice_at_error = _instant(notice["observed_at"])
                if not later_source:
                    blockers.append("resolution_source_missing")
                if later_at_error:
                    blockers.append(f"resolution_time_{later_at_error}")
                if notice_at_error:
                    blockers.append(f"notice_time_{notice_at_error}")
                if later_at and notice_at and later_at <= notice_at:
                    blockers.append("resolution_not_after_notice")
            if entry and state in _RESOLVED_STATES and not blockers:
                outcome = {"status": "resolved_confirmed", "source": later_source, "observed_at": later.get("observed_at")}
                ledger.fact(f"Notice {notice['id']} observed as {state}.", source_refs=[later_source],
                            observed_at=later.get("observed_at"))
            elif notice["id"] in pending_submissions:
                outcome = {"status": "awaiting_dependency", "reason": "submission_without_response"}
            elif entry and state in _RESOLVED_STATES:
                outcome = {"status": "verifying", "reason": blockers[0], "blockers": blockers}
            elif entry:
                outcome = {"status": "open", "state": state}
            elif later_conflict:
                outcome = {"status": "verifying", "reason": "later_state_scope_mismatch"}
            elif later:
                outcome = {"status": "verifying", "reason": "notice_not_observed_in_later_state"}
            else:
                outcome = {"status": "pending", "reason": "no_later_observation"}
            previous = [item for item in history if text(item.get("key")) == notice["key"] and item.get("resolved_at")]
            outcome.update({"notice_id": notice["id"], "history_preserved": True, "recurrence_count": len(previous)})
            if previous:
                findings.append(Finding(f"recurrence-{notice['id']}", f"Notice {notice['id']} recurred after {len(previous)} earlier resolution(s).",
                                        "confirmed" if all(text(item.get("source")) for item in previous) else "hypothesis", "high"))
            outcomes.append(outcome)
        statuses = {item["status"] for item in outcomes}
        if not outcomes:
            case_state = "pending"
        elif statuses == {"resolved_confirmed"}:
            case_state = "resolved"
        elif "awaiting_dependency" in statuses:
            case_state = "awaiting_dependency"
        else:
            case_state = "verifying"
        if payload.get("conclusion_requested") and case_state != "resolved":
            findings.append(Finding("conclusion-blocked", "Resolution is not confirmed by a later observation; the case stays open.",
                                    "confirmed", "high"))
        return {"case_state": case_state, "outcomes": outcomes}

    def inventory(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    assess = inventory


_CONTENT_FIELDS = {"title", "bullet_points", "description", "search_terms", "backend_search_terms"}


class CatalogAgent(DomainSpecialist):
    """SPEC-28: identity map, structural validation, catalog path and field-level proposal."""

    specialty = "catalog"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        ledger = StatementLedger()
        findings: list[Finding] = []
        missing = self._missing(payload, ("product_id",))
        identity_map, identity = self._identities(payload, scope, findings, ledger, missing)
        if not payload.get("observed") and not payload.get("links"):
            missing.append("catalog_snapshot")
        report, coverage = self._validate_fields(payload, scope, findings, ledger, missing)
        path, decision, family = self._choose_path(payload, identity_map, findings, ledger, missing)
        base_version = payload.get("base_version")
        current_version = payload.get("current_base_version")
        stale_base = bool(base_version and current_version and base_version != current_version)
        if stale_base:
            findings.append(Finding("stale-base", "Catalog base changed after preparation; review is required.", "confirmed", "high"))
        changes, handoffs = self._changes(payload, report, base_version)
        if changes and not base_version:
            missing.append("base_version")
        blockers = [name for name, active in (("stale_base", stale_base), ("ambiguous_identity", identity["ambiguous_skus"]),
                                              ("missing_base_version", changes and not base_version),
                                              ("required_value_unknown", any(row["blocks_package"] for row in report))) if active]
        for change in changes:
            ledger.action("apply_catalog_field_change", field=change["field"], base_version=base_version)
        proposal = Proposal(_ref("catalog", payload), "prepare_field_correction", tuple(changes), authorization_required=True,
                            verification="re-read the catalog snapshot and compare base_version")
        result_check = self._result_check(payload, scope, changes, proposal.ref)
        return self._finish(payload, findings, ledger, proposals=[proposal], missing=missing, metadata={
            "path": path, "path_decision": decision, "variation_family": family,
            "identity_map": identity_map, "identity": identity, "field_report": report,
            "requirements_coverage": coverage, "base_version": base_version, "requires_recheck": stale_base,
            "field_diffs": [f.code for f in findings], "handoffs": handoffs,
            "execution_gate": {"ready_for_authorization": not blockers, "blockers": blockers},
            "result_check": result_check,
        })

    def _identities(self, payload: Mapping[str, Any], scope: Any, findings: list[Finding], ledger: StatementLedger,
                    missing: list[str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        identity_map: list[dict[str, Any]] = []
        excluded: list[dict[str, Any]] = []
        asins_by_sku: dict[str, set[str]] = {}
        for index, link in enumerate(as_list(payload.get("links"))):
            if not isinstance(link, Mapping):
                excluded.append({"index": index, "reason": "invalid_record"})
                continue
            conflict = scope_conflict(link, scope)
            sku, asin = text(link.get("sku")), text(link.get("asin"))
            if conflict:
                # Other-scope rows are never merged; only the collision is recorded, not their data.
                excluded.append({"index": index, "reason": conflict, "sku_collision": bool(sku)})
                continue
            status = "complete" if sku and asin else "incomplete"
            entry = {"asin": asin, "sku": sku, "offer_id": link.get("offer_id"), "account_id": scope.account_id,
                     "marketplace_id": scope.marketplace_id, "state": link.get("state", "observed"),
                     "key": f"{scope.account_id}|{scope.marketplace_id}|{sku or '?'}", "link_status": status,
                     "provenance": provenance(link)}
            identity_map.append(entry)
            if status == "incomplete":
                findings.append(Finding(f"incomplete-link-{index}", "Catalog link lacks ASIN or SKU; it is not used as identity.", "hypothesis"))
            if sku:
                asins_by_sku.setdefault(sku, set()).update({asin} if asin else set())
            ledger.fact(f"Link {sku or '?'} -> {asin or '?'} in state {entry['state']}.", provenance=entry["provenance"])
        ambiguous = sorted(sku for sku, asins in asins_by_sku.items() if len(asins) > 1)
        for sku in ambiguous:
            missing.append(f"identity_resolution:{sku}")
            findings.append(Finding(f"ambiguous-identity-{sku}", "The same SKU points to more than one ASIN; mutation is blocked.",
                                    "confirmed", "high"))
        return identity_map, {"ambiguous_skus": ambiguous, "excluded_links": excluded,
                              "cross_scope_collisions": sum(1 for item in excluded if item.get("sku_collision"))}

    def _validate_fields(self, payload: Mapping[str, Any], scope: Any, findings: list[Finding], ledger: StatementLedger,
                         missing: list[str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        expected = as_mapping(payload.get("expected"))
        observed = as_mapping(payload.get("observed"))
        expected_sources = as_mapping(payload.get("expected_sources"))
        field_evidence = as_mapping(payload.get("field_evidence"))
        requirements: dict[str, Mapping[str, Any]] = {}
        ignored: list[dict[str, Any]] = []
        for req in as_list(payload.get("category_requirements")):
            if not isinstance(req, Mapping) or not text(req.get("field")):
                continue
            if text(req.get("marketplace_id")) and req["marketplace_id"] != scope.marketplace_id:
                ignored.append({"field": req["field"], "reason": "other_marketplace_requirement"})
            elif not text(req.get("source")):
                ignored.append({"field": req["field"], "reason": "requirement_without_source"})
            else:
                requirements[str(req["field"])] = req
        unavailable = payload.get("category_requirements_available") is False
        if unavailable:
            missing.append("category_requirements")
        coverage = {"status": "partial" if unavailable or ignored or not requirements else "observed",
                    "ignored_requirements": ignored}
        report = []
        for name in unique(list(expected) + [key for key, req in requirements.items() if req.get("required")]):
            exp, obs, req = expected.get(name), observed.get(name), requirements.get(name)
            required = bool(req and req.get("required"))
            source = expected_sources.get(name) or list(refs(field_evidence.get(name))) or None
            blocks = False
            if obs is None:
                status = "unavailable"
                action = "supply_value" if required or exp is not None else "confirm_observation"
                if name in expected:
                    findings.append(Finding(f"missing-{name}", f"Field {name} was not observed.", "unavailable"))
                blocks = required and exp is None
            elif exp is None:
                status, action = "no_reference", "confirm_expected_value"
                blocks = required
            elif not isinstance(obs, type(exp)) and not (isinstance(obs, (int, float)) and isinstance(exp, (int, float))):
                status, action = "invalid_type", "correct_to_expected"
                findings.append(Finding(f"invalid-{name}", f"Field {name} has an unexpected type.", "confirmed", "high",
                                        refs(field_evidence.get(name))))
            elif obs != exp:
                status, action = "divergent", "correct_to_expected"
                findings.append(Finding(f"mismatch-{name}", f"Field {name} differs from validated expectation.", "confirmed",
                                        evidence_refs=refs(field_evidence.get(name))))
            else:
                status, action = "consistent", "none"
            if blocks:
                missing.append(f"expected:{name}")
            if status in ("divergent", "invalid_type"):
                ledger.fact(f"Field {name} observed as {obs!r}, expected {exp!r}.", source_refs=refs(field_evidence.get(name)))
            report.append({"field": name, "observed": obs, "expected": exp, "status": status, "action": action,
                           "expected_source": source, "required": required,
                           "requirement_source": req.get("source") if req else None, "blocks_package": blocks})
        return report, coverage

    def _choose_path(self, payload: Mapping[str, Any], identity_map: list[dict[str, Any]], findings: list[Finding],
                     ledger: StatementLedger, missing: list[str]) -> tuple[str, dict[str, Any], dict[str, Any] | None]:
        match = as_mapping(payload.get("catalog_match"))
        search = as_mapping(payload.get("catalog_search"))
        observed_asins = {item["asin"] for item in identity_map if item["asin"]}
        asin = text(match.get("asin")) or text(payload.get("asin"))
        evidence = refs(match.get("evidence_refs"))
        if asin and (evidence or asin in observed_asins):
            path = "existing_offer"
            decision = {"basis": "proven_match", "asin": asin, "evidence_refs": list(evidence),
                        "matched_on": list(as_list(match.get("matched_on")))}
            ledger.fact(f"Product matches existing catalog item {asin}.", source_refs=evidence)
        elif asin:
            path, decision = "needs_review", {"basis": "match_without_evidence", "asin": asin}
            missing.append("match_evidence")
        elif search.get("performed") and search.get("result") == "no_match" and refs(search.get("evidence_refs")):
            path = "new_catalog"
            decision = {"basis": "documented_no_match", "evidence_refs": list(refs(search.get("evidence_refs"))),
                        "separate_actions": ["create_product", "create_offer"]}
            ledger.recommend("Create a new catalog item, then a separate offer.", source_refs=refs(search.get("evidence_refs")))
        else:
            path, decision = "needs_review", {"basis": "existence_not_checked"}
            missing.append("catalog_existence_check")
        requested = text(payload.get("path"))
        if requested and requested != path:
            decision["requested_path"] = requested
            findings.append(Finding("path-conflict", f"Requested path {requested} is not supported by evidence; {path} is kept.",
                                    "confirmed", "high"))
        family = as_mapping(payload.get("variation_family"))
        family_result = None
        if family:
            validated = bool(text(family.get("rule_ref")) and family.get("rule_validated") is True and text(family.get("justification")))
            family_result = {"parent": family.get("parent"), "children": list(as_list(family.get("children"))),
                             "theme": family.get("theme"), "rule_ref": family.get("rule_ref"),
                             "status": "proposed" if validated else "pending_validation"}
            if not validated:
                missing.append("variation_rule_validation")
                findings.append(Finding("variation-family-unvalidated", "Variation grouping lacks a validated rule or justification.",
                                        "hypothesis", "high"))
            else:
                ledger.action("create_variation_family", parent=family.get("parent"))
        return path, decision, family_result

    def _changes(self, payload: Mapping[str, Any], report: list[dict[str, Any]],
                 base_version: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        editability = as_mapping(payload.get("field_editability"))
        changes, handoffs = [], []
        for row in report:
            if row["status"] not in ("divergent", "invalid_type") and not (row["status"] == "unavailable" and row["expected"] is not None):
                continue
            editable = str(editability.get(row["field"], "unknown"))
            destination = "content" if row["field"] in _CONTENT_FIELDS else "catalog"
            entry = {"field": row["field"], "from": row["observed"], "to": row["expected"], "source": row["expected_source"],
                     "base_version": base_version, "editable": editable, "destination": destination,
                     "authorization_required": True, "external_mutation": "not_executed"}
            if editable == "no" or destination == "content":
                handoffs.append({**entry, "reason": "not_editable" if editable == "no" else "content_owned_field"})
            else:
                changes.append(entry)
        return changes, handoffs

    @staticmethod
    def _result_check(payload: Mapping[str, Any], scope: Any, changes: list[dict[str, Any]], proposal_ref: str) -> dict[str, Any]:
        readback = as_mapping(payload.get("readback"))
        rejection = as_mapping(payload.get("rejection"))
        accepted = payload.get("submission_status") == "accepted"
        blockers: list[str] = []
        linked = False
        if readback:
            conflict = scope_conflict(readback, scope)
            if conflict:
                blockers.append(f"readback_{conflict}")
            if not text(readback.get("product_id")) or text(readback.get("product_id")) != text(payload.get("product_id")):
                blockers.append("readback_product_mismatch")
            if text(readback.get("proposal_ref")) and text(readback.get("proposal_ref")) != proposal_ref:
                blockers.append("readback_change_mismatch")
            linked = not blockers
            if not text(readback.get("source")):
                blockers.append("readback_source_missing")
            read_at, read_error = _instant(readback.get("observed_at"))
            submitted_at, submitted_error = _instant(payload.get("submitted_at"))
            if read_error:
                blockers.append(f"readback_time_{read_error}")
            if submitted_error:
                blockers.append(f"submission_time_{submitted_error}")
            if read_at and submitted_at and read_at <= submitted_at:
                blockers.append("readback_not_after_submission")
            if not changes:
                blockers.append("no_change_to_verify")
            fields = as_mapping(readback.get("fields")) if linked else {}
            for item in changes:
                if item["field"] not in fields:
                    blockers.append(f"field_omitted:{item['field']}")
                elif fields[item["field"]] != item["to"]:
                    blockers.append(f"field_mismatch:{item['field']}")
        if rejection:
            status = "rejected"
        elif readback and not blockers:
            status = "confirmed"
        elif accepted:
            status = "submitted_unconfirmed"
        elif readback:
            status = "not_confirmed"
        else:
            status = "not_submitted"
        fields = as_mapping(readback.get("fields")) if linked else {}
        # Values from a readback of another context or product are never echoed.
        return {"status": status, "blockers": unique(blockers), "proposal_ref": proposal_ref,
                "readback_source": readback.get("source") if linked else None,
                "readback_at": readback.get("observed_at") if linked else None,
                "fields": [{"field": item["field"], "expected": item["to"], "observed": fields.get(item["field"]),
                            "present": item["field"] in fields} for item in changes] if linked else [],
                "rejection": {"code": rejection.get("code"), "message": redact(rejection.get("message"))} if rejection else None}

    def inspect(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    review = inspect


class MarketAgent(DomainSpecialist):
    """SPEC-29: intent map, competitive frame, opportunity queue and briefing."""

    specialty = "market"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        ledger = StatementLedger()
        terms = payload.get("search_terms") or payload.get("intent_signals") or []
        if not terms:
            return self._finish(payload, [], ledger, proposals=[], missing=["search_terms"], metadata={})
        findings: list[Finding] = []
        missing: list[str] = []
        limitations: list[str] = []
        product_attributes = {str(item) for item in as_list(payload.get("product_attributes"))}
        if not product_attributes:
            missing.append("validated_product_attributes")
        rejected: list[dict[str, Any]] = []
        terms = self._in_scope(terms, scope, "search_terms", rejected)
        intent_groups, excluded = self._intents(payload, terms, product_attributes, findings, ledger, limitations)
        alternatives, comparison = self._compare(payload, scope, limitations, ledger, rejected)
        opportunities = self._opportunities(payload, self._in_scope(payload.get("opportunities"), scope, "opportunities", rejected),
                                            intent_groups, findings, ledger, missing)
        briefing = self._briefing(payload, scope, intent_groups, excluded, alternatives, opportunities, limitations)
        if briefing["revalidation_required"]:
            missing.append("source_revalidation")
        proposals = [Proposal(_ref("market", payload), "deliver_briefing", ({"briefing_version": briefing["version"],
                                                                             "next_owners": briefing["next_owners"]},),
                              authorization_required=True,
                              verification="destination confirms briefing use and source freshness")] if intent_groups else []
        return self._finish(payload, findings, ledger, proposals=proposals, missing=missing, metadata={
            "alternatives": alternatives, "ranking": "fixture_only", "intent_groups": intent_groups,
            "excluded_terms": excluded, "limitations": unique(limitations),
            "revalidate_before_use": bool(limitations) or briefing["revalidation_required"],
            "comparison": comparison, "opportunities": opportunities, "briefing": briefing,
            "rejected_records": rejected,
        })

    @staticmethod
    def _in_scope(records: Any, scope: Any, collection: str, rejected: list[dict[str, Any]]) -> list[Any]:
        """Drop records of another account/marketplace before any value is copied."""
        kept = []
        for index, item in enumerate(as_list(records)):
            conflict = scope_conflict(item, scope) if isinstance(item, Mapping) else None
            if conflict:
                rejected.append({"collection": collection, "index": index, "reason": conflict})
            else:
                kept.append(item)
        return kept

    def _intents(self, payload: Mapping[str, Any], terms: Any, product_attributes: set[str], findings: list[Finding],
                 ledger: StatementLedger, limitations: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        brand_terms = {normalize_term(item) for item in as_list(payload.get("brand_terms"))}
        groups: dict[str, dict[str, Any]] = {}
        excluded: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for raw in as_list(terms):
            item = raw if isinstance(raw, Mapping) else {"term": raw}
            term = str(item.get("term", ""))
            normalized = normalize_term(term)
            attributes = {str(value) for value in as_list(item.get("attributes"))}
            if not normalized:
                continue
            if item.get("compatible") is False or (attributes and product_attributes and not attributes.intersection(product_attributes)):
                excluded.append({"term": term, "reason": "incompatible_with_product",
                                 "unsupported_attributes": sorted(attributes - product_attributes)})
                continue
            need = text(item.get("need")) or "unclassified"
            if (normalized, need) in seen:
                continue
            seen.add((normalized, need))
            source = text(item.get("source"))
            if not source:
                limitations.append("term_source_missing")
            group = groups.setdefault(need, {"need": need, "terms": [], "supported_attributes": [], "evidence_refs": [],
                                             "occasions": [], "applications": []})
            group["terms"].append({"term": term, "normalized": normalized, "source": source,
                                   "observed_at": item.get("observed_at"), "provenance": provenance(item),
                                   "query_type": "brand" if normalized in brand_terms or item.get("brand") else "generic"})
            group["supported_attributes"] = sorted(set(group["supported_attributes"]) | (attributes & product_attributes))
            group["evidence_refs"] = unique(group["evidence_refs"] + list(refs(item.get("evidence_refs"))) + ([source] if source else []))
            for key, target in (("occasion", "occasions"), ("application", "applications")):
                if text(item.get(key)) and item[key] not in group[target]:
                    group[target].append(item[key])
        intent_groups = []
        for group in groups.values():
            # Legacy flat fields keep earlier consumers working.
            first = group["terms"][0]
            intent_groups.append({**group, "term": first["term"], "attributes": group["supported_attributes"],
                                  "source": first["source"], "observed_at": first["observed_at"]})
            findings.append(Finding("intent", f"Intent signal: {first['term']}", "hypothesis", evidence_refs=tuple(group["evidence_refs"])))
            ledger.hypothesis(f"Buyers searching for {group['need']} may match this product.", source_refs=group["evidence_refs"])
        return intent_groups, excluded

    def _compare(self, payload: Mapping[str, Any], scope: Any, limitations: list[str], ledger: StatementLedger,
                 rejected: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        alternatives = []
        excluded = []
        for index, item in enumerate(as_list(payload.get("alternatives"))):
            if not isinstance(item, Mapping):
                continue
            conflict = scope_conflict(item, scope)
            if conflict:
                # Neither identifiers nor prices of out-of-scope rows are copied.
                excluded.append({"index": index, "reason": conflict, "note": "not_extrapolated"})
                rejected.append({"collection": "alternatives", "index": index, "reason": conflict})
                continue
            alternatives.append({"id": item.get("id"), "price": item.get("price"), "shipping": item.get("shipping"),
                                 "currency": item.get("currency"), "observed_at": item.get("observed_at"),
                                 "personalization": item.get("personalization"), "condition": item.get("condition"),
                                 "marketplace_id": scope.marketplace_id, "provenance": provenance(item)})
        if any(item["shipping"] is None for item in alternatives):
            limitations.append("shipping_condition_missing")
        if any(not item["observed_at"] for item in alternatives):
            limitations.append("observation_date_missing")
        conflicts = []
        by_id: dict[Any, list[dict[str, Any]]] = {}
        for item in alternatives:
            by_id.setdefault(item["id"], []).append(item)
        for alt_id, rows in by_id.items():
            if len({(row["price"], row["shipping"]) for row in rows}) > 1:
                conflicts.append({"id": alt_id, "observations": rows, "status": "both_preserved"})
                limitations.append("inconsistent_observations")
        currencies = {item["currency"] for item in alternatives if item["currency"]}
        own_currency = text(payload.get("currency"))
        if len(currencies | ({own_currency} if own_currency else set())) > 1:
            limitations.append("currency_not_comparable")
        min_sample = payload.get("min_sample")
        if alternatives and len(by_id) < (min_sample if isinstance(min_sample, int) and min_sample > 0 else 3):
            limitations.append("small_sample")
        own_price = payload.get("price")
        comparable = [item for item in alternatives if isinstance(item["price"], (int, float))
                      and isinstance(item["shipping"], (int, float))]
        conclusive = bool(alternatives) and not ({"shipping_condition_missing", "currency_not_comparable", "inconsistent_observations",
                                                  "observation_date_missing"} & set(limitations))
        delivered = sorted(item["price"] + item["shipping"] for item in comparable)
        comparison = {"sample_size": len(by_id), "excluded": excluded, "conflicts": conflicts,
                      "competitiveness": "sample_relative" if conclusive and isinstance(own_price, (int, float)) else "not_concluded",
                      "delivered_price_range": [delivered[0], delivered[-1]] if conclusive and delivered else None,
                      "scope_note": "observed sample only; not extrapolated to the whole marketplace"}
        for item in alternatives:
            ledger.fact(f"Alternative {item['id']} observed at price {item['price']}.", observed_at=item["observed_at"],
                        provenance=item["provenance"])
        return alternatives, comparison

    def _opportunities(self, payload: Mapping[str, Any], records: list[Any], intent_groups: list[dict[str, Any]],
                       findings: list[Finding], ledger: StatementLedger, missing: list[str]) -> list[dict[str, Any]]:
        needs = {group["need"] for group in intent_groups}
        queue = []
        for index, raw in enumerate(records):
            if not isinstance(raw, Mapping) or not text(raw.get("hypothesis")):
                continue
            oid = text(raw.get("id")) or f"opportunity-{index}"
            evidence = refs(raw.get("evidence_refs"))
            gaps = []
            volume = raw.get("search_volume")
            volume_status = "absent"
            if volume is not None:
                volume_status = "measured" if text(raw.get("volume_source")) else "unsourced"
                if volume_status == "unsourced":
                    gaps.append("volume_source")
            owner = text(raw.get("next_owner"))
            if owner not in ("content", "ads"):
                gaps.append("next_owner")
            if not text(raw.get("expected_benefit")):
                gaps.append("expected_benefit")
            if raw.get("basis") in ("single_search_position", "single_search_absence"):
                gaps.append("repeated_observation")
            linked = text(raw.get("need")) in needs
            confidence = "supported" if evidence and linked and not gaps else "tentative"
            score = (2 if evidence else 0) + (1 if linked else 0) - len(as_list(raw.get("dependencies")))
            queue.append({"id": oid, "hypothesis": raw["hypothesis"], "confidence": confidence,
                          "expected_benefit": raw.get("expected_benefit"), "dependencies": list(as_list(raw.get("dependencies"))),
                          "next_owner": owner, "evidence_refs": list(evidence), "linked_intent": linked,
                          "search_volume": volume if volume_status == "measured" else None, "volume_status": volume_status,
                          "missing_data": gaps, "priority_score": score,
                          "priority_basis": "evidence(2) + linked intent(1) - dependencies; volume is not scored"})
            missing.extend(f"opportunity:{oid}:{gap}" for gap in gaps)
            ledger.hypothesis(str(raw["hypothesis"]), source_refs=evidence, confidence=confidence)
            if raw.get("basis") == "single_search_absence":
                findings.append(Finding(f"no-deindex-claim-{oid}", "One search without the item does not confirm de-indexing.", "hypothesis"))
        queue.sort(key=lambda item: (-item["priority_score"], item["id"]))
        for rank, item in enumerate(queue, start=1):
            item["rank"] = rank
            if item["confidence"] == "supported":
                ledger.recommend(f"Route {item['id']} to {item['next_owner']}.", source_refs=item["evidence_refs"])
        return queue

    @staticmethod
    def _briefing(payload: Mapping[str, Any], scope: Any, intent_groups: list[dict[str, Any]], excluded: list[dict[str, Any]],
                  alternatives: list[dict[str, Any]], opportunities: list[dict[str, Any]], limitations: list[str]) -> dict[str, Any]:
        max_age = payload.get("max_source_age_days")
        use_at = text(payload.get("use_at"))
        stale = []
        if use_at and isinstance(max_age, (int, float)):
            try:
                reference = datetime.fromisoformat(use_at.replace("Z", "+00:00"))
                for group in intent_groups:
                    for term in group["terms"]:
                        observed = text(term["observed_at"])
                        if not observed:
                            continue
                        age = reference - datetime.fromisoformat(observed.replace("Z", "+00:00"))
                        if age.days > max_age:
                            stale.append({"term": term["term"], "observed_at": observed})
            except ValueError as exc:
                raise DomainInputError("invalid_timestamp", "use_at and observed_at must be ISO-8601") from exc
        body = {"product_id": payload.get("product_id"), "marketplace_id": scope.marketplace_id,
                "research_at": payload.get("research_at"),
                "intents": [{"need": g["need"], "terms": [t["term"] for t in g["terms"]],
                             "supported_attributes": g["supported_attributes"], "evidence_refs": g["evidence_refs"]}
                            for g in intent_groups],
                "excluded_terms": excluded, "alternatives": [item["id"] for item in alternatives],
                "opportunities": [{"id": item["id"], "confidence": item["confidence"], "next_owner": item["next_owner"]}
                                  for item in opportunities],
                "limitations": unique(limitations)}
        feedback = as_mapping(payload.get("briefing_feedback"))
        return {**body, "version": stable_hash(body, "brief"),
                "next_owners": unique(item["next_owner"] for item in opportunities if item["next_owner"]),
                "stale_sources": stale, "revalidation_required": bool(stale),
                "feedback": {"used": feedback.get("used"), "notes": feedback.get("notes")} if feedback else None}

    def discover(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    brief = discover


class ContentAgent(DomainSpecialist):
    """SPEC-30: claim checklist, field composition, visual plan and versioned package."""

    specialty = "content"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        ledger = StatementLedger()
        findings: list[Finding] = []
        missing = self._missing(payload, ("product_id",))
        claims, pending_fields, questions = self._claims(payload, findings, ledger, missing)
        fields, rules_status = self._compose(payload, claims, pending_fields, findings, missing)
        assets = self._assets(payload, findings, ledger, missing)
        package = self._package(payload, scope, claims, fields, assets, rules_status, missing, findings, ledger)
        proposal = Proposal(_ref("content", payload), "prepare_listing_package", changes=tuple(package["diff"]),
                            authorization_required=True, verification="human review and listing schema validation")
        ledger.action("publish_listing_package", package_version=package["version"])
        return self._finish(payload, findings, ledger, proposals=[proposal], missing=missing, metadata={
            "claims": claims, "questions": questions, "fields": fields, "validation": rules_status,
            "assets": assets, "package": package, "publication_ready": package["publication_ready"],
        })

    def _claims(self, payload: Mapping[str, Any], findings: list[Finding], ledger: StatementLedger,
                missing: list[str]) -> tuple[list[dict[str, Any]], set[str], list[str]]:
        facts = as_mapping(payload.get("product_facts"))
        pending: set[str] = set()
        questions: list[str] = []
        for name, value in facts.items():
            values = [item.get("value") if isinstance(item, Mapping) else item for item in as_list(value)] if isinstance(value, list) else [value]
            if len({repr(item) for item in values}) > 1:
                pending.add(str(name))
                missing.append(f"fact_conflict:{name}")
                findings.append(Finding(f"fact-conflict-{name}", f"Sources disagree on {name}; the field stays pending.", "unavailable", "high"))
                questions.append(f"Which value of {name} is confirmed, and by which document?")
        checklist = []
        unsupported = conflicting = False
        for index, claim in enumerate(as_list(payload.get("claims"))):
            if not isinstance(claim, Mapping):
                continue
            evidence = refs(claim.get("evidence_refs"))
            fact_key = text(claim.get("fact"))
            kind = text(claim.get("kind")) or "technical"
            if kind == "certification" and not evidence:
                status = "question"
                questions.append(f"Is there proof for the certification '{claim.get('text')}'?")
            elif claim.get("conflict") or (fact_key and fact_key in pending):
                status, conflicting = "conflict", True
            elif not evidence:
                status, unsupported = "unsupported", True
                findings.append(Finding("unsupported-claim", "Claim lacks a supplied evidence reference.", "unavailable"))
                questions.append(f"Which evidence supports '{claim.get('text')}'?")
            else:
                status = "supported"
                ledger.fact(str(claim.get("text")), source_refs=evidence)
            checklist.append({"id": text(claim.get("id")) or f"claim-{index}", "text": claim.get("text"), "kind": kind,
                              "field": text(claim.get("field")), "fact": fact_key, "evidence_refs": list(evidence),
                              "status": status, "provenance": provenance(claim)})
            if status != "supported" and text(claim.get("field")):
                pending.add(str(claim["field"]))
        if unsupported:
            missing.append("evidence_for_claims")
        if conflicting:
            missing.append("conflicting_claims")
            findings.append(Finding("conflicting-claim", "Conflicting technical values remain pending.", "unavailable", "high"))
        return checklist, pending, questions

    def _compose(self, payload: Mapping[str, Any], claims: list[dict[str, Any]], pending: set[str], findings: list[Finding],
                 missing: list[str]) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
        supported = [claim for claim in claims if claim["status"] == "supported"]
        draft = as_mapping(payload.get("draft"))
        composed: dict[str, Any] = dict(draft)
        if not draft and supported:
            facts = as_mapping(payload.get("product_facts"))
            title_parts = [str(facts[key]) for key in ("brand", "name") if isinstance(facts.get(key), (str, int, float))]
            composed = {"title": " ".join(title_parts) or None,
                        "bullet_points": [str(claim["text"]) for claim in supported],
                        "description": " ".join(str(claim["text"]) for claim in supported),
                        "search_terms": [str(term) for term in as_list(payload.get("intent_terms"))]}
        rules = as_mapping(payload.get("marketplace_rules"))
        rules_missing = payload.get("marketplace_rules_available") is False or not rules
        if payload.get("marketplace_rules_available") is False or (composed and not rules):
            missing.append("marketplace_rules")
        fields: dict[str, dict[str, Any]] = {}
        for name, value in composed.items():
            rule = as_mapping(rules.get(name))
            refs_for_field = unique(ref for claim in supported if claim["field"] in (None, name) for ref in claim["evidence_refs"])
            issues = []
            limit = rule.get("max_length")
            measured = sum(len(str(item)) for item in value) if isinstance(value, list) else len(str(value or ""))
            if isinstance(limit, int) and measured > limit:
                issues.append(f"exceeds_max_length:{limit}")
            if rule.get("required") and not value:
                issues.append("required_value_missing")
            if name in pending:
                validation = "pending"
            elif issues:
                validation = "invalid"
                findings.append(Finding(f"invalid-field-{name}", f"Field {name} violates a consulted rule.", "confirmed", "high",
                                        refs(rule.get("source_ref"))))
            elif not rule:
                validation = "pending"
            else:
                validation = "valid"
            fields[name] = {"name": name, "value": value, "claim_refs": refs_for_field, "validation": validation,
                            "issues": issues, "rule_ref": rule.get("source_ref")}
        if not composed:
            missing.append("composable_content")
        status = "partial" if rules_missing or any(item["validation"] != "valid" for item in fields.values()) else "complete"
        return fields, {"status": status, "rules_available": not rules_missing}

    def _assets(self, payload: Mapping[str, Any], findings: list[Finding], ledger: StatementLedger,
                missing: list[str]) -> list[dict[str, Any]]:
        offered = {str(item) for item in as_list(payload.get("offered_options"))}
        aplus = text(payload.get("aplus_eligibility")) or "unknown"
        plan = []
        for index, asset in enumerate(as_list(payload.get("assets"))):
            if not isinstance(asset, Mapping):
                continue
            aid = text(asset.get("id")) or f"asset-{index}"
            kind = text(asset.get("type")) or "image"
            stage = text(asset.get("stage")) or "brief"
            if stage not in ("brief", "produced", "validated"):
                stage = "brief"
            status = "included"
            reasons = []
            if asset.get("usage_rights") is not True:
                status = "excluded"
                reasons.append("usage_rights_unconfirmed")
            shown = {str(item) for item in as_list(asset.get("represents_options"))}
            if shown and offered and not shown <= offered:
                status = "excluded"
                reasons.append("shows_options_not_sold")
            if kind == "aplus" and aplus != "confirmed":
                status = "conditional" if status == "included" else status
                reasons.append("aplus_eligibility_unconfirmed")
            if not text(asset.get("objective")):
                missing.append(f"asset:{aid}:objective")
            plan.append({"id": aid, "type": kind, "stage": stage, "order": asset.get("order", index + 1),
                         "content_hash": stable_hash(dict(asset), "asset"),
                         "objective": asset.get("objective"), "requirements": list(as_list(asset.get("requirements"))),
                         "status": status, "reasons": reasons, "is_final_asset": stage == "validated" and status == "included",
                         "publication_promised": False, "provenance": provenance(asset)})
            if status != "included":
                findings.append(Finding(f"asset-{status}-{aid}", f"Asset {aid} is {status}: {', '.join(reasons)}.", "confirmed"))
            if stage == "brief":
                ledger.recommend(f"Produce asset {aid} ({kind}) from its brief.")
        plan.sort(key=lambda item: (item["order"] if isinstance(item["order"], int) else 10**6, item["id"]))
        return plan

    def _package(self, payload: Mapping[str, Any], scope: Any, claims: list[dict[str, Any]],
                 fields: dict[str, dict[str, Any]], assets: list[dict[str, Any]],
                 rules_status: dict[str, Any], missing: list[str], findings: list[Finding],
                 ledger: StatementLedger) -> dict[str, Any]:
        current = as_mapping(payload.get("current_content"))
        base_version = payload.get("base_version")
        diff = []
        for name, item in fields.items():
            if current.get(name) == item["value"]:
                continue
            diff.append({"field": name, "before": current.get(name), "after": item["value"], "sources": item["claim_refs"],
                         "validation": item["validation"], "pending": item["validation"] != "valid",
                         "base_version": base_version, "authorization_required": True,
                         "external_mutation": "not_executed"})
        # The version identifies exactly what a reviewer saw: context, product,
        # field values with their sources, claim evidence and full asset records.
        body = {"account_id": scope.account_id, "marketplace_id": scope.marketplace_id,
                "product_id": text(payload.get("product_id")), "base_version": base_version,
                "fields": {name: {"value": item["value"], "claim_refs": item["claim_refs"]} for name, item in fields.items()},
                "claims": sorted((claim["id"], str(claim["text"]), claim["status"], tuple(claim["evidence_refs"])) for claim in claims),
                "assets": [(item["id"], item["status"], item["content_hash"]) for item in assets]}
        version = stable_hash(body, "pkg")
        review = as_mapping(payload.get("review"))
        reviewed = text(review.get("package_version"))
        review_state = "none"
        if reviewed:
            review_state = "current" if reviewed == version else "invalidated"
            if review_state == "invalidated":
                findings.append(Finding("review-invalidated", "The package changed after review; the earlier review does not authorize it.",
                                        "confirmed", "high"))
                missing.append("package_review")
        if diff and not base_version:
            missing.append("base_version")
        ready = rules_status["status"] == "complete" and not unique(missing) and review_state == "current"
        if ready:
            ledger.recommend("Package is ready for an authorized publication request.")
        return {"version": version, "base_version": base_version, "diff": diff, "review_state": review_state,
                "previous_version": text(payload.get("previous_package_version")), "publication_ready": ready,
                "final_assets": [item["id"] for item in assets if item["is_final_asset"]],
                "publication_status": "not_published"}

    def compose(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    prepare = compose


class CustomAgent(SpecialistAgent):
    specialty = "custom"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        need = payload.get("personalization_need")
        missing = ["personalization_need"] if not need else []
        if payload.get("local_rules_confirmed") is False:
            missing.append("local_rules")
        if payload.get("eligibility") in (None, "unknown"):
            missing.append("eligibility")
        if payload.get("eligibility") == "not_eligible":
            findings = [Finding("not-eligible", "Account is not eligible in this region; alternatives are required.", "confirmed", "high")]
            return self._result(payload, findings, missing=missing, status="waiting_data", metadata={"eligibility": "not_eligible"})
        findings = [Finding("need", str(need), "confirmed")] if need else []
        options = payload.get("options") or []
        invalid_options = [item.get("id") for item in options if isinstance(item, Mapping) and item.get("fabricable") is False]
        if invalid_options:
            findings.append(Finding("unfabricable-option", "At least one option cannot be manufactured.", "unavailable"))
            missing.append("valid_option")
        if any(isinstance(item, Mapping) and (item.get("cost") is None or item.get("lead_time") is None) for item in options):
            missing.append("option_cost_or_lead_time")
        proposal = Proposal(_ref("custom", payload), "prepare_custom_design", verification="validate buyer-to-production flow") if need else None
        return self._result(payload, findings, proposals=[proposal] if proposal else [], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"options": options,
                                                                                           "invalid_options": invalid_options,
                                                                                           "eligibility": payload.get("eligibility", "unknown")})

    def assess(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    evaluate = assess


class LogisticsAgent(SpecialistAgent):
    specialty = "logistics"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        stock = payload.get("stock")
        capacity = payload.get("capacity")
        missing = self._missing(payload, ("stock", "capacity"))
        if payload.get("coverage") is False:
            missing.append("regional_offer_coverage")
        if isinstance(capacity, Mapping) and (capacity.get("period") is None or capacity.get("unit") is None):
            missing.append("capacity_period_or_unit")
        findings = []
        if isinstance(stock, (int, float)) and stock <= 0:
            findings.append(Finding("stockout", "Stock is zero or negative; acquisition should be constrained.", "confirmed", "high"))
        if isinstance(capacity, (int, float)) and capacity <= 0:
            findings.append(Finding("capacity", "Fulfilment capacity is unavailable.", "confirmed", "high"))
        alternatives = []
        for option in payload.get("alternatives", ()):
            if not isinstance(option, Mapping):
                continue
            incompatible = option.get("personalization_compatible") is False
            alternatives.append({"id": option.get("id"), "cost": option.get("cost"), "lead_time": option.get("lead_time"),
                                 "status": "excluded" if incompatible else "candidate", "reason": "personalization_incompatible" if incompatible else None})
        proposal = Proposal(_ref("logistics", payload), "prepare_capacity_plan", verification="verify stock and capacity after authorized change")
        return self._result(payload, findings, proposals=[proposal], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"alternatives": alternatives,
                                                                                           "coverage": "unknown" if missing else "observed",
                                                                                           "expansion_limits": {"stock": stock, "capacity": capacity}})

    def diagnose(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    compare = diagnose


class FinanceAgent(SpecialistAgent):
    specialty = "finance"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        required = ("price", "unit_cost")
        missing = self._missing(payload, required)
        findings: list[Finding] = []
        contribution = None
        currencies = {str(payload.get("currency")), str(payload.get("cost_currency", payload.get("currency")))} - {"None"}
        if len(currencies) > 1:
            missing.append("currency_conversion")
        if payload.get("price") == 0:
            missing.append("nonzero_revenue_for_ratio")
        if not missing:
            contribution = float(payload["price"]) - float(payload["unit_cost"]) - float(payload.get("fees", 0)) - float(payload.get("acquisition_cost", 0))
            findings.append(Finding("contribution", f"Contribution estimate: {contribution:.2f}", "confirmed"))
        if payload.get("personalization_cost") is None and payload.get("personalization_required"):
            missing.append("personalization_cost")
        if payload.get("cost_version") is None:
            missing.append("cost_version")
        proposal = Proposal(_ref("finance", payload), "prepare_price_scenario", verification="reconcile fees and currency before decision")
        return self._result(payload, findings, proposals=[proposal], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"contribution": contribution,
                            "formula": "price - unit_cost - fees - acquisition_cost",
                            "currency": payload.get("currency"), "cost_version": payload.get("cost_version"),
                            "revalidate_limits": bool(payload.get("material_cost_change"))})

    def simulate(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    calculate = simulate


class AdsAgent(SpecialistAgent):
    specialty = "ads"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        missing = self._missing(payload, ("objective", "budget"))
        for key in ("aptitude_evidence", "margin_evidence", "capacity_evidence", "eligibility_evidence"):
            if not payload.get(key):
                missing.append(key)
        if payload.get("capacity_blocked", False):
            missing.append("capacity")
        if payload.get("readiness_version") and payload.get("current_readiness_version") and payload["readiness_version"] != payload["current_readiness_version"]:
            missing.append("readiness_revalidation")
        readiness = not missing
        findings = [Finding("readiness", "Acquisition is ready for a bounded proposal." if readiness else "Acquisition is not ready; no campaign is created.",
                            "confirmed" if readiness else "unavailable", "normal" if readiness else "high")]
        proposal = Proposal(_ref("ads", payload), "prepare_bounded_campaign",
                            changes=tuple({"field": key, "value": payload.get(key)} for key in ("products", "targeting", "bids", "budget")),
                            verification="verify spend and delivery against approved budget") if readiness else None
        return self._result(payload, findings, proposals=[proposal] if proposal else [], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"readiness": readiness,
                                                                                           "readiness_version": payload.get("readiness_version"),
                                                                                           "spend_containment": bool(payload.get("spend_report_stale"))})

    def prepare_campaign(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    assess_readiness = prepare_campaign


class IntelligenceAgent(SpecialistAgent):
    specialty = "intelligence"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        required = ("period", "metrics", "baseline_ref")
        missing = self._missing(payload, required)
        confounders = payload.get("confounders") or []
        if payload.get("currency") and payload.get("metric_currency") and payload["currency"] != payload["metric_currency"]:
            missing.append("currency_compatibility")
        if payload.get("denominator") and payload.get("metric_denominator") and payload["denominator"] != payload["metric_denominator"]:
            missing.append("denominator_compatibility")
        if payload.get("history_sufficient") is False:
            missing.append("sufficient_history")
        classification = "inconclusive" if missing or confounders else "supported"
        finding_class = "confirmed" if not missing else "unavailable"
        findings = [Finding("analysis", f"Analysis classification: {classification}.", finding_class)]
        return self._result(payload, findings, missing=missing, status="waiting_data" if missing else "completed",
                            metadata={"classification": classification, "confounders": confounders,
                                      "baseline": {"ref": payload.get("baseline_ref"), "filters": payload.get("filters", {}),
                                                    "events": payload.get("events", ())},
                                      "method": payload.get("method", "descriptive"),
                                      "limitations": list(payload.get("limitations", ())) + (['confounders_present'] if confounders else [])})

    def evaluate(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    analyze_series = evaluate


class ExperimentsAgent(SpecialistAgent):
    specialty = "experiments"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        required = ("hypothesis", "primary_metric", "design")
        missing = self._missing(payload, required)
        if not payload.get("metric_source_ref"):
            missing.append("metric_source_ref")
        if not payload.get("guardrails"):
            missing.append("guardrails")
        if payload.get("intervention_authorized") is False:
            missing.append("intervention_authorization")
        if payload.get("intervention_changed_after_approval"):
            missing.append("intervention_reapproval")
        findings = [Finding("design", str(payload.get("design")), "confirmed")] if payload.get("design") else []
        proposal = Proposal(_ref("experiment", payload), "prepare_authorized_intervention", verification="monitor guardrails and preserve original decision rules") if not missing else None
        return self._result(payload, findings, proposals=[proposal] if proposal else [], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"state": "ready" if not missing else "draft",
                                                                                           "decision_rules": payload.get("decision_rules", ()),
                                                                                           "guardrails": payload.get("guardrails", ())})

    def design(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    evaluate_experiment = design


class RulesAgent(SpecialistAgent):
    specialty = "rules"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        required = ("source_ref", "source_kind", "consulted_at")
        missing = self._missing(payload, required)
        kind = payload.get("source_kind")
        classification = "confirmed" if kind in ("official", "business") and not missing else "unavailable"
        scope = payload.get("rule_scope") or {}
        requested = payload.get("requested_scope") or {}
        if requested and any(requested.get(key) and scope.get(key) and requested[key] not in scope[key] for key in ("marketplace_ids", "categories", "programs")):
            missing.append("applicability_validation")
            classification = "unavailable"
        if payload.get("conflicting_rule_refs"):
            missing.append("rule_conflict_resolution")
            classification = "unavailable"
        findings = [Finding("rule", "Rule retained with source and applicability limits.", classification)]
        return self._result(payload, findings, missing=missing, status="waiting_data" if missing else "completed",
                            metadata={"rule_status": "reviewed" if classification == "confirmed" else "draft",
                                      "scope": scope, "affected_decisions": list(payload.get("affected_decisions", ())),
                                      "revalidation_tasks": list(payload.get("affected_decisions", ())) if payload.get("new_version") else [],
                                      "preserve_previous_version": bool(payload.get("new_version"))})

    def register_rule(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    def retrieve(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    contextualize = retrieve


class ProgramsAgent(SpecialistAgent):
    specialty = "programs"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        required = ("program", "need")
        missing = self._missing(payload, required)
        eligibility = payload.get("eligibility", "unknown")
        if payload.get("local_availability") is False:
            eligibility = "unknown"
        recommendation = "suitable" if eligibility == "confirmed" and payload.get("costs_validated", False) else "inconclusive"
        findings = [Finding("recommendation", f"Recommendation is {recommendation}; proposal is not an enrollment.",
                            "confirmed" if eligibility == "confirmed" else "unavailable")]
        if eligibility == "unknown":
            missing.append("local_eligibility")
        if not payload.get("costs_validated", False):
            missing.append("validated_costs")
        proposal = Proposal(_ref("program", payload), "prepare_program_proposal", verification="human authorization and external confirmation") if not missing else None
        return self._result(payload, findings, proposals=[proposal] if proposal else [], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"eligibility": eligibility,
                            "recommendation": recommendation, "alternatives": list(payload.get("alternatives", ())),
                            "support": {"draft_ref": payload.get("draft_ref"), "authorization_ref": payload.get("authorization_ref"),
                                        "send_status": "sent" if payload.get("external_reference") and payload.get("authorization_ref") else "not_requested",
                                        "external_reference": payload.get("external_reference")}})

    def assess_program(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    assess = assess_program

