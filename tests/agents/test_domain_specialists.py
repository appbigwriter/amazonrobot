"""Story-level tests for the domain specialists of SPEC-27..30.

All inputs come from ``fixtures/specialists_domain.json`` (provenance=fixture).
No test calls a remote service; every proposal must stay unexecuted.
"""

import copy
import json
from pathlib import Path

import pytest

from app.agents import AccountHealthAgent, CatalogAgent, ContentAgent, MarketAgent

FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "specialists_domain.json").read_text(encoding="utf-8"))
SCOPE = FIXTURES["scope"]


def payload(name, **overrides):
    body = copy.deepcopy(FIXTURES[name])
    body.update(overrides)
    return {"scope": copy.deepcopy(SCOPE), **body}


def assert_no_mutation(result):
    assert result.metadata["external_mutation"] == "not_executed"
    assert all(item.authorization_required for item in result.proposals)
    assert result.metadata["scope"]["account_id"] == SCOPE["account_id"]
    assert result.metadata["scope"]["marketplace_id"] == SCOPE["marketplace_id"]


# --- common contract -------------------------------------------------------

@pytest.mark.parametrize("agent", [AccountHealthAgent(), CatalogAgent(), MarketAgent(), ContentAgent()])
def test_invalid_payload_and_scope_fail_structurally(agent):
    assert agent.analyze(["not", "a", "mapping"]).errors[0]["code"] == "invalid_payload"
    assert agent.analyze({"scope": "acct"}).errors[0]["code"] == "invalid_scope"
    waiting = agent.analyze({"scope": {"account_id": "a"}})
    assert waiting.status == "waiting_data" and waiting.missing_data == ["missing_scope:marketplace_id"]


@pytest.mark.parametrize("agent", [CatalogAgent(), MarketAgent(), ContentAgent()])
def test_product_and_marketplace_outside_scope_are_rejected(agent):
    assert agent.analyze({"scope": SCOPE, "product_id": "prod-other"}).errors[0]["code"] == "product_scope_mismatch"
    other = agent.analyze({"scope": SCOPE, "marketplace_id": "A1PA6795UKMFR9"})
    assert other.status == "failed" and other.errors[0]["code"] == "marketplace_scope_mismatch"


def test_results_are_serializable_and_separate_statement_kinds():
    for agent, name in ((AccountHealthAgent(), "account_health"), (CatalogAgent(), "catalog"),
                        (MarketAgent(), "market"), (ContentAgent(), "content")):
        result = agent.analyze(payload(name))
        json.dumps(result.to_dict())
        statements = result.metadata["statements"]
        assert set(statements) == {"facts", "hypotheses", "recommendations", "missing_data", "actions_requiring_authorization"}
        assert set(result.missing_data) <= set(statements["missing_data"])
        assert all(item["external_mutation"] == "not_executed" for item in statements["actions_requiring_authorization"])
        assert_no_mutation(result)


# --- SPEC-27 ---------------------------------------------------------------

def test_us_27_01_inventory_keeps_origin_date_scope_and_original_text():
    result = AccountHealthAgent().inventory(payload("account_health"))
    first = result.metadata["notice_inventory"][0]
    assert (first["source"], first["observed_at"], first["scope"]) == ("assisted-import-2026-12-01", "2026-12-01T09:00:00Z", "asin:B0FIXTURE1")
    assert first["original_text"] == "Provide an invoice for brand MugCo." and first["provenance"] == "fixture"
    assert result.metadata["coverage"] == "observed" and result.metadata["health_claim"] == "not_asserted"


def test_us_27_01_no_access_is_not_a_healthy_account():
    result = AccountHealthAgent().inventory(payload("account_health", access=False, notices=[]))
    assert result.status == "waiting_data" and result.metadata["coverage"] == "unavailable"
    assert "notices" in result.missing_data and result.metadata["health_claim"] == "not_asserted"


def test_us_27_01_incomplete_notice_reduces_coverage_and_other_scope_is_rejected():
    body = payload("account_health")
    del body["notices"][1]["observed_at"]
    body["notices"].append({"id": "N-X", "account_id": "acct-other", "text": "x"})
    result = AccountHealthAgent().analyze(body)
    assert result.metadata["coverage"] == "partial"
    assert "notice:N-CLAIM-2:observed_at" in result.missing_data
    assert result.metadata["rejected_records"] == [{"index": 2, "reason": "account_scope_mismatch"}]
    assert all(item["id"] != "N-X" for item in result.metadata["notice_inventory"])


def test_us_27_02_rule_document_matrix_and_other_region_stays_to_validate():
    result = AccountHealthAgent().analyze(payload("account_health"))
    matrix = result.metadata["rule_document_matrix"]
    us = next(row for row in matrix if row["rule_ref"] == "rule-invoice-us")
    assert us["applicability"] == "applicable" and us["document_source"] == "seller-central-help:fixture"
    assert us["document_status"] == "missing" and "document:N-DOC-1:supplier_invoice" in result.missing_data
    eu = next(row for row in matrix if row["rule_ref"] == "rule-invoice-eu")
    assert eu["applicability"] == "to_validate" and eu["reason"] == "other_marketplace_reference"
    assert eu["requirement"] == "to_validate" and "document:N-DOC-1:eu_responsible_person" not in result.missing_data


def test_us_27_02_conflicting_rules_become_pending_and_block_publication():
    body = payload("account_health")
    body["rules"].append({"ref": "rule-invoice-us-2", "marketplace_ids": [SCOPE["marketplace_id"]], "source": "help:fixture",
                          "consulted_at": "2026-11-30", "notice_types": ["documentation"],
                          "conflicting_rule_refs": ["rule-invoice-us"]})
    result = AccountHealthAgent().analyze(body)
    assert result.status == "waiting_data" and "rule_conflict:N-DOC-1" in result.missing_data
    assert result.metadata["publication_blocked_refs"] == ["rule-invoice-us", "rule-invoice-us-2"]


def test_us_27_03_plan_has_owner_documents_and_completion_criterion():
    result = AccountHealthAgent().analyze(payload("account_health", documents=[{"kind": "supplier_invoice"}]))
    plan = result.metadata["correction_plan"]
    assert [task["notice_id"] for task in plan] == ["N-DOC-1"]  # hypotheses do not become tasks
    task = plan[0]
    assert task["owner"] == "ops-manager" and task["documents"] == ["supplier_invoice"]
    assert task["completion"] and task["handoff"] == "programs_support" and task["external_mutation"] == "not_executed"
    assert result.proposals[0].action == "prepare_correction" and result.proposals[0].changes[0]["notice_id"] == "N-DOC-1"


def test_us_27_03_send_request_without_authorization_yields_only_a_draft():
    result = AccountHealthAgent().analyze(payload("account_health", support_request={
        "notice_id": "N-DOC-1", "body": "Attached invoice.", "send_requested": True}))
    draft = result.metadata["support_draft"]
    assert draft["status"] == "draft" and draft["send_status"] == "not_sent"
    assert "support_send_authorization" in result.missing_data
    assert any(f.code == "support-send-not-authorized" for f in result.findings)
    authorized = AccountHealthAgent().analyze(payload("account_health", support_request={
        "notice_id": "N-DOC-1", "send_requested": True, "authorization_ref": "auth-1"}))
    assert authorized.metadata["support_draft"]["send_status"] == "not_sent"  # sending is a separate executor action


def test_us_27_04_confirmed_resolution_and_submission_waiting_response():
    resolved = AccountHealthAgent().analyze(payload("account_health", later_state={
        "source": "assisted-import-2026-12-09", "observed_at": "2026-12-09T08:00:00Z",
        "notices": [{"id": "N-DOC-1", "state": "resolved"}, {"id": "N-CLAIM-2", "state": "resolved"}]}))
    outcome = resolved.metadata["verification"]["outcomes"][0]
    assert outcome["status"] == "resolved_confirmed" and outcome["source"] == "assisted-import-2026-12-09"
    assert resolved.metadata["verification"]["case_state"] == "resolved"
    assert len(resolved.metadata["notice_inventory"]) == 2  # history is preserved
    waiting = AccountHealthAgent().analyze(payload("account_health", conclusion_requested=True,
                                                   submissions=[{"notice_id": "N-DOC-1", "submitted_at": "2026-12-05"}]))
    assert waiting.metadata["verification"]["case_state"] == "awaiting_dependency"
    assert any(f.code == "conclusion-blocked" for f in waiting.findings)


def test_us_27_04_missing_from_later_read_is_not_resolution_and_recurrence_is_counted():
    body = payload("account_health", later_state={"source": "s", "observed_at": "2026-12-09", "notices": []},
                   history=[{"key": "documentation:Provide an invoice for brand MugCo.", "resolved_at": "2026-06-01", "source": "case-12"}])
    result = AccountHealthAgent().analyze(body)
    outcome = result.metadata["verification"]["outcomes"][0]
    assert outcome["status"] == "verifying" and outcome["recurrence_count"] == 1
    assert any(f.code == "recurrence-N-DOC-1" for f in result.findings)


# --- SPEC-28 ---------------------------------------------------------------

def test_us_28_01_two_offers_stay_separate_and_cross_account_sku_is_not_merged():
    result = CatalogAgent().inspect(payload("catalog"))
    mapped = result.metadata["identity_map"]
    assert [(item["sku"], item["state"]) for item in mapped] == [("MUG-RED", "active"), ("MUG-RED-FBA", "inactive")]
    assert all(item["account_id"] == SCOPE["account_id"] for item in mapped)
    assert result.metadata["identity"]["ambiguous_skus"] == []
    assert result.metadata["identity"]["cross_scope_collisions"] == 1
    assert "acct-fixture-2" not in json.dumps(result.to_dict())


def test_us_28_01_same_sku_two_asins_in_scope_blocks_mutation():
    body = payload("catalog")
    body["links"].append({"asin": "B0FIXTURE2", "sku": "MUG-RED"})
    result = CatalogAgent().inspect(body)
    assert result.metadata["identity"]["ambiguous_skus"] == ["MUG-RED"]
    assert "ambiguous_identity" in result.metadata["execution_gate"]["blockers"]


def test_us_28_02_field_report_separates_divergent_unavailable_and_partial_coverage():
    result = CatalogAgent().inspect(payload("catalog"))
    report = {row["field"]: row for row in result.metadata["field_report"]}
    assert report["item_weight"]["status"] == "divergent" and report["item_weight"]["expected_source"] == "spec-sheet-v3"
    assert report["capacity_ml"]["status"] == "unavailable" and report["capacity_ml"]["requirement_source"] == "category-schema:fixture"
    assert report["material"]["status"] == "consistent"
    assert "voltage" not in report  # requirement of another marketplace is not invented here
    assert result.metadata["requirements_coverage"]["status"] == "partial"


def test_us_28_03_proven_match_proposes_existing_offer_and_requested_new_item_is_refused():
    result = CatalogAgent().inspect(payload("catalog", path="new_catalog"))
    assert result.metadata["path"] == "existing_offer"
    assert any(f.code == "path-conflict" for f in result.findings)
    unchecked = CatalogAgent().inspect(payload("catalog", catalog_match={}))
    assert unchecked.metadata["path"] == "needs_review" and "catalog_existence_check" in unchecked.missing_data


def test_us_28_03_variation_family_without_rule_stays_pending():
    result = CatalogAgent().inspect(payload("catalog", variation_family={"parent": "MUG", "children": ["MUG-RED"], "theme": "color"}))
    assert result.metadata["variation_family"]["status"] == "pending_validation"
    assert "variation_rule_validation" in result.missing_data


def test_us_28_04_diff_carries_source_and_stale_base_requires_review():
    result = CatalogAgent().inspect(payload("catalog"))
    change = next(item for item in result.proposals[0].changes if item["field"] == "item_weight")
    assert change["from"] == 0.5 and change["to"] == 0.4 and change["source"] == "spec-sheet-v3"
    assert change["base_version"] == "snap-7" and change["external_mutation"] == "not_executed"
    assert result.metadata["execution_gate"]["ready_for_authorization"] is True
    stale = CatalogAgent().inspect(payload("catalog", current_base_version="snap-8"))
    assert stale.metadata["requires_recheck"] and "stale_base" in stale.metadata["execution_gate"]["blockers"]


def test_us_28_04_result_check_needs_readback_and_redacts_rejection():
    accepted = CatalogAgent().inspect(payload("catalog", submission_status="accepted"))
    assert accepted.metadata["result_check"]["status"] == "submitted_unconfirmed"
    confirmed = CatalogAgent().inspect(payload("catalog", submitted_at="2026-12-02T10:00:00Z", readback={
        "source": "r", "product_id": "prod-mug-1", "observed_at": "2026-12-03T10:00:00Z",
        "fields": {"item_weight": 0.4, "capacity_ml": 350}}))
    assert confirmed.metadata["result_check"]["status"] == "confirmed"
    rejected = CatalogAgent().inspect(payload("catalog", rejection={"code": "8541", "message": "Contact ops@example.com about 1234567890123"}))
    assert rejected.metadata["result_check"]["rejection"] == {"code": "8541",
                                                              "message": "Contact [redacted-email] about [redacted-number]"}


# --- SPEC-29 ---------------------------------------------------------------

def test_us_29_01_intents_link_need_attribute_source_and_exclude_incompatible_term():
    result = MarketAgent().discover(payload("market"))
    gift = next(group for group in result.metadata["intent_groups"] if group["need"] == "gift")
    assert [term["term"] for term in gift["terms"]] == ["Red Ceramic Mug"]  # duplicate normalized away
    assert gift["supported_attributes"] == ["ceramic", "red"] and gift["evidence_refs"] == ["search-terms-report:fixture"]
    assert result.metadata["excluded_terms"][0]["term"] == "travel mug stainless"
    brand = next(group for group in result.metadata["intent_groups"] if group["need"] == "brand")
    assert brand["terms"][0]["query_type"] == "brand"


def test_us_29_01_unvalidated_product_attributes_wait_for_data():
    result = MarketAgent().discover(payload("market", product_attributes=[]))
    assert result.status == "waiting_data" and "validated_product_attributes" in result.missing_data


def test_us_29_02_comparison_identifies_conditions_and_missing_shipping_blocks_conclusion():
    result = MarketAgent().discover(payload("market"))
    assert result.metadata["comparison"]["competitiveness"] == "sample_relative"
    assert result.metadata["comparison"]["delivered_price_range"] == [17.5, 26.5]
    body = payload("market")
    body["alternatives"][0]["shipping"] = None
    limited = MarketAgent().discover(body)
    assert limited.metadata["comparison"]["competitiveness"] == "not_concluded"
    assert "shipping_condition_missing" in limited.metadata["limitations"]


def test_us_29_02_conflicting_observations_are_preserved_and_other_marketplace_not_extrapolated():
    body = payload("market")
    body["alternatives"].append({"id": "alt-1", "price": 18.0, "shipping": 0, "currency": "USD", "observed_at": "2026-11-22"})
    body["alternatives"].append({"id": "alt-de", "price": 9.0, "shipping": 0, "marketplace_id": "A1PA6795UKMFR9"})
    result = MarketAgent().discover(body)
    comparison = result.metadata["comparison"]
    assert comparison["conflicts"][0]["id"] == "alt-1" and len(comparison["conflicts"][0]["observations"]) == 2
    assert comparison["excluded"] == [{"index": 4, "reason": "marketplace_scope_mismatch", "note": "not_extrapolated"}]
    assert comparison["competitiveness"] == "not_concluded"


def test_us_29_03_priorities_show_benefit_dependencies_owner_and_ignore_unsourced_volume():
    result = MarketAgent().discover(payload("market"))
    first, second = result.metadata["opportunities"]
    assert first["id"] == "op-gift" and first["confidence"] == "supported" and first["next_owner"] == "content"
    assert second["volume_status"] == "unsourced" and second["search_volume"] is None
    assert "opportunity:op-volume:volume_source" in result.missing_data
    assert "120000" not in json.dumps(result.metadata["briefing"])


def test_us_29_03_single_search_absence_is_not_a_deindex_diagnosis():
    result = MarketAgent().discover(payload("market", opportunities=[{
        "id": "op-x", "hypothesis": "Item missing from search.", "basis": "single_search_absence", "next_owner": "content"}]))
    assert any(f.code == "no-deindex-claim-op-x" and f.classification == "hypothesis" for f in result.findings)


def test_us_29_04_briefing_is_versioned_and_stale_source_requires_revalidation():
    fresh = MarketAgent().brief(payload("market", use_at="2026-12-01", max_source_age_days=30))
    briefing = fresh.metadata["briefing"]
    assert briefing["version"].startswith("brief-") and briefing["intents"] and briefing["limitations"] is not None
    assert briefing["revalidation_required"] is False and fresh.proposals[0].action == "deliver_briefing"
    assert MarketAgent().brief(payload("market")).metadata["briefing"]["version"] == briefing["version"]  # deterministic
    stale = MarketAgent().brief(payload("market", use_at="2027-03-01", max_source_age_days=30))
    assert stale.metadata["briefing"]["revalidation_required"] and "source_revalidation" in stale.missing_data


def test_us_29_04_invalid_timestamp_fails_structurally():
    result = MarketAgent().brief(payload("market", use_at="yesterday", max_source_age_days=30))
    assert result.status == "failed" and result.errors[0]["code"] == "invalid_timestamp"


# --- SPEC-30 ---------------------------------------------------------------

def test_us_30_01_claims_link_sources_and_conflicting_dimension_stays_pending():
    result = ContentAgent().compose(payload("content"))
    claims = {item["id"]: item for item in result.metadata["claims"]}
    assert claims["c-material"]["status"] == "supported" and claims["c-material"]["evidence_refs"] == ["spec-sheet-v3"]
    assert claims["c-height"]["status"] == "conflict" and "fact_conflict:height_cm" in result.missing_data
    assert claims["c-cert"]["status"] == "question"
    assert "FDA" not in str(result.metadata["fields"]["title"]["value"])


def test_us_30_02_composition_validates_rules_and_missing_rules_is_partial():
    body = payload("content", product_facts={"brand": "MugCo", "name": "Red Ceramic Mug 350 ml", "material": "ceramic"},
                   claims=[{"id": "c-material", "text": "Made of ceramic", "field": "bullet_points", "evidence_refs": ["spec-sheet-v3"]}])
    result = ContentAgent().compose(body)
    fields = result.metadata["fields"]
    assert fields["title"]["value"] == "MugCo Red Ceramic Mug 350 ml" and fields["title"]["validation"] == "valid"
    assert fields["bullet_points"]["claim_refs"] == ["spec-sheet-v3"]
    assert result.metadata["validation"]["status"] == "complete"
    no_rules = ContentAgent().compose({**body, "marketplace_rules": {}})
    assert no_rules.metadata["validation"]["status"] == "partial" and "marketplace_rules" in no_rules.missing_data
    assert no_rules.metadata["publication_ready"] is False


def test_us_30_02_rule_violation_is_invalid_not_trimmed():
    body = payload("content", draft={"title": "x" * 120}, claims=[])
    result = ContentAgent().compose(body)
    assert result.metadata["fields"]["title"]["validation"] == "invalid"
    assert result.metadata["fields"]["title"]["value"] == "x" * 120


def test_us_30_03_visual_plan_orders_assets_and_conditions_aplus():
    result = ContentAgent().compose(payload("content"))
    assets = result.metadata["assets"]
    assert [item["id"] for item in assets] == ["img-main", "img-blue", "aplus-1"]
    assert assets[0]["is_final_asset"] and assets[0]["objective"] == "main product photo"
    assert assets[1]["status"] == "excluded" and "shows_options_not_sold" in assets[1]["reasons"]
    assert assets[2]["status"] == "conditional" and assets[2]["publication_promised"] is False
    assert assets[2]["stage"] == "brief" and not assets[2]["is_final_asset"]
    assert result.metadata["package"]["final_assets"] == ["img-main"]


def test_us_30_04_diff_has_sources_and_old_review_does_not_authorize_new_version():
    body = payload("content", product_facts={"brand": "MugCo", "name": "Red Ceramic Mug 350 ml"},
                   claims=[{"id": "c-material", "text": "Made of ceramic", "field": "bullet_points", "evidence_refs": ["spec-sheet-v3"]}],
                   assets=[])
    first = ContentAgent().compose(body)
    version = first.metadata["package"]["version"]
    title = next(item for item in first.proposals[0].changes if item["field"] == "title")
    assert title["before"] == "Mug" and title["after"] == "MugCo Red Ceramic Mug 350 ml" and title["base_version"] == "listing-v4"
    reviewed = ContentAgent().compose({**body, "review": {"package_version": version}})
    assert reviewed.metadata["package"]["review_state"] == "current" and reviewed.metadata["publication_ready"] is True
    assert reviewed.metadata["package"]["publication_status"] == "not_published"
    changed = ContentAgent().compose({**body, "draft": {"title": "MugCo Mug"}, "review": {"package_version": version}})
    assert changed.metadata["package"]["review_state"] == "invalidated"
    assert changed.metadata["publication_ready"] is False and "package_review" in changed.missing_data
