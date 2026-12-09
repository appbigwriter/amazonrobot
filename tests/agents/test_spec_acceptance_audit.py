from app.agents import (AccountHealthAgent, AdsAgent, CatalogAgent, ContentAgent,
                         CustomAgent, ExperimentsAgent, FinanceAgent, IntelligenceAgent,
                         LogisticsAgent, MarketAgent, ProgramsAgent, RulesAgent)


SCOPE = {"scope": {"account_id": "a1", "marketplace_id": "m1", "product_ids": ["p1"]}}


def test_account_inventory_keeps_source_and_unknown_coverage():
    result = AccountHealthAgent().analyze({**SCOPE, "notices": [{"text": "doc", "source": "import-1", "observed_at": "2026-01-01", "scope": "account"}], "observed_at": "2026-01-01"})
    assert result.metadata["notice_inventory"][0]["source"] == "import-1"
    unknown = AccountHealthAgent().analyze({**SCOPE, "access": False})
    assert unknown.status == "waiting_data" and unknown.metadata["coverage"] == "unavailable"


def test_catalog_stale_base_requires_recheck():
    result = CatalogAgent().inspect({**SCOPE, "product_id": "p1", "base_version": "v1", "current_base_version": "v2"})
    assert result.metadata["requires_recheck"]


def test_market_excludes_incompatible_terms_and_marks_shipping_gap():
    result = MarketAgent().discover({**SCOPE, "product_attributes": ["blue"], "search_terms": [
        {"term": "blue mug", "attributes": ["blue"]}, {"term": "red shoe", "attributes": ["red"]}],
        "alternatives": [{"id": "x", "price": 10}]})
    assert result.metadata["excluded_terms"][0]["term"] == "red shoe"
    assert "shipping_condition_missing" in result.metadata["limitations"]


def test_content_conflict_and_missing_rules_stay_pending():
    result = ContentAgent().compose({**SCOPE, "product_id": "p1", "claims": [{"text": "x", "conflict": True, "evidence_refs": ["e1"]}], "marketplace_rules_available": False})
    assert result.status == "waiting_data"
    assert "conflicting_claims" in result.missing_data and "marketplace_rules" in result.missing_data


def test_custom_and_logistics_reject_ambiguous_inputs():
    custom = CustomAgent().assess({**SCOPE, "personalization_need": "engraving", "eligibility": "confirmed", "options": [{"id": "o1", "fabricable": False}]})
    assert custom.status == "waiting_data" and "valid_option" in custom.missing_data
    logistics = LogisticsAgent().diagnose({**SCOPE, "stock": 5, "capacity": {"value": 2}, "coverage": True})
    assert logistics.status == "waiting_data" and "capacity_period_or_unit" in logistics.missing_data


def test_finance_and_ads_require_reproducible_gate_inputs():
    finance = FinanceAgent().calculate({**SCOPE, "price": 20, "unit_cost": 5, "currency": "USD", "cost_currency": "EUR", "cost_version": "v1"})
    assert finance.status == "waiting_data" and "currency_conversion" in finance.missing_data
    ads = AdsAgent().assess_readiness({**SCOPE, "objective": "sales", "budget": 10})
    assert ads.status == "waiting_data" and "margin_evidence" in ads.missing_data


def test_intelligence_experiments_rules_and_programs_keep_conflicts_explicit():
    intelligence = IntelligenceAgent().analyze({**SCOPE, "period": "p", "metrics": ["sales"], "baseline_ref": "b", "confounders": ["price_change"]})
    assert intelligence.metadata["classification"] == "inconclusive"
    experiment = ExperimentsAgent().design({**SCOPE, "hypothesis": "h", "primary_metric": "sales", "design": "observational"})
    assert experiment.status == "waiting_data" and "metric_source_ref" in experiment.missing_data
    rule = RulesAgent().contextualize({**SCOPE, "source_ref": "r", "source_kind": "official", "consulted_at": "2026-01-01", "conflicting_rule_refs": ["r2"]})
    assert rule.status == "waiting_data" and "rule_conflict_resolution" in rule.missing_data
    program = ProgramsAgent().assess({**SCOPE, "program": "A+", "need": "content", "eligibility": "confirmed", "costs_validated": False})
    assert program.status == "waiting_data" and "validated_costs" in program.missing_data

