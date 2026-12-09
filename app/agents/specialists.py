"""Deterministic specialist agents for SPEC-27..38.

Specialists consume imported/fixture records and return proposals only. They do
not call a remote service; missing facts are surfaced as ``missing_data``.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import replace
from typing import Any, Mapping

from app.contracts import AgentResult, AgentSpec, EvidenceRef, Finding, Proposal, ensure_scope, utc_now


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


class AccountHealthAgent(SpecialistAgent):
    specialty = "health"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        findings: list[Finding] = []
        inventory = []
        for index, notice in enumerate(payload.get("notices", ())):
            if not isinstance(notice, Mapping):
                continue
            classification = notice.get("classification", "unavailable")
            findings.append(Finding(f"notice-{index}", str(notice.get("text", "unclassified notice")), classification,
                                    str(notice.get("severity", "normal")), tuple(notice.get("evidence_refs", ()))))
            inventory.append({"source": notice.get("source"), "observed_at": notice.get("observed_at"),
                              "scope": notice.get("scope"), "classification": classification,
                              "required_documents": list(notice.get("required_documents", ()))})
        missing = self._missing(payload, ("observed_at",))
        if payload.get("access") is False or not payload.get("notices"):
            findings.append(Finding("coverage-unknown", "No account notices were supplied; account health is not confirmed.", "unavailable"))
            missing.append("notices")
        proposal = Proposal(_ref("health", payload), "prepare_correction", authorization_required=True,
                            verification="recheck the same notice scope after authorized correction") if findings else None
        return self._result(payload, findings, proposals=[proposal] if proposal else [], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"notice_inventory": inventory,
                                                                                           "coverage": "unavailable" if missing else "observed"})

    def inventory(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    assess = inventory


class CatalogAgent(SpecialistAgent):
    specialty = "catalog"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        findings = []
        identity_map = []
        for link in payload.get("links", ()):
            if isinstance(link, Mapping):
                identity_map.append({"asin": link.get("asin"), "sku": link.get("sku"), "offer_id": link.get("offer_id"),
                                     "account_id": scope.account_id, "marketplace_id": scope.marketplace_id,
                                     "state": link.get("state", "observed")})
        for field, expected in (payload.get("expected") or {}).items():
            observed = (payload.get("observed") or {}).get(field)
            if observed is None:
                findings.append(Finding(f"missing-{field}", f"Field {field} was not observed.", "unavailable"))
            elif observed != expected:
                refs = tuple((payload.get("field_evidence") or {}).get(field, ()))
                findings.append(Finding(f"mismatch-{field}", f"Field {field} differs from validated expectation.", "confirmed", evidence_refs=refs))
        path = payload.get("path") or ("existing_offer" if payload.get("asin") else "needs_review")
        missing = self._missing(payload, ("product_id",))
        if not payload.get("observed") and not payload.get("links"):
            missing.append("catalog_snapshot")
        if payload.get("category_requirements_available") is False:
            missing.append("category_requirements")
        base_version = payload.get("base_version")
        current_version = payload.get("current_base_version")
        stale_base = bool(base_version and current_version and base_version != current_version)
        if stale_base:
            findings.append(Finding("stale-base", "Catalog base changed after preparation; review is required.", "confirmed", "high"))
        proposal = Proposal(_ref("catalog", payload), "prepare_field_correction", tuple({"field": f} for f in (payload.get("observed") or {})),
                            verification="re-read the catalog snapshot and compare base_version")
        return self._result(payload, findings, proposals=[proposal], missing=missing,
                            status="waiting_data" if missing else "completed", metadata={"path": path,
                            "identity_map": identity_map, "base_version": base_version,
                            "requires_recheck": stale_base, "field_diffs": [f.code for f in findings]})

    def inspect(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    review = inspect


class MarketAgent(SpecialistAgent):
    specialty = "market"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        terms = payload.get("search_terms") or payload.get("intent_signals") or []
        product_attributes = set(payload.get("product_attributes") or ())
        intent_groups = []
        excluded = []
        for raw in terms:
            item = raw if isinstance(raw, Mapping) else {"term": raw}
            term = str(item.get("term", ""))
            attributes = set(item.get("attributes") or ())
            if item.get("compatible") is False or (attributes and product_attributes and not attributes.intersection(product_attributes)):
                excluded.append({"term": term, "reason": "incompatible_with_product"})
                continue
            intent_groups.append({"term": term, "need": item.get("need"), "attributes": list(attributes),
                                  "source": item.get("source"), "observed_at": item.get("observed_at")})
        findings = [Finding("intent", f"Intent signal: {item['term']}", "hypothesis") for item in intent_groups]
        alternatives = payload.get("alternatives") or []
        if not terms:
            return self._result(payload, findings, missing=["search_terms"], status="waiting_data")
        normalized_alternatives = [{"id": item.get("id"), "price": item.get("price"), "shipping": item.get("shipping"),
                                    "observed_at": item.get("observed_at"), "personalization": item.get("personalization")}
                                   for item in alternatives if isinstance(item, Mapping)]
        limitations = ["shipping_condition_missing"] if any(item.get("shipping") is None for item in normalized_alternatives) else []
        return self._result(payload, findings, metadata={"alternatives": normalized_alternatives, "ranking": "fixture_only",
                                                         "intent_groups": intent_groups, "excluded_terms": excluded,
                                                         "limitations": limitations, "revalidate_before_use": bool(limitations)})

    def discover(self, payload: Mapping[str, Any]) -> AgentResult:
        return self.analyze(payload)

    brief = discover


class ContentAgent(SpecialistAgent):
    specialty = "content"

    def _analyze(self, payload: Mapping[str, Any], scope: Any) -> AgentResult:
        claims = payload.get("claims") or []
        unsupported = [claim for claim in claims if isinstance(claim, Mapping) and not claim.get("evidence_refs")]
        conflicts = [claim for claim in claims if isinstance(claim, Mapping) and claim.get("conflict")]
        findings = [Finding("unsupported-claim", "Claim lacks a supplied evidence reference.", "unavailable") for _ in unsupported]
        missing = self._missing(payload, ("product_id", "marketplace_id"))
        proposal = Proposal(_ref("content", payload), "prepare_listing_package",
                            changes=tuple({"field": key, "value": value} for key, value in (payload.get("draft") or {}).items()),
                            verification="human review and listing schema validation")
        if unsupported:
            missing.append("evidence_for_claims")
        if conflicts:
            missing.append("conflicting_claims")
            findings.append(Finding("conflicting-claim", "Conflicting technical values remain pending.", "unavailable", "high"))
        if payload.get("marketplace_rules_available") is False:
            missing.append("marketplace_rules")
        return self._result(payload, findings, proposals=[proposal], missing=missing,
                            status="waiting_data" if missing else "completed")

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

