from team_amazon.recommendations import recommend, recommend_ads, recommend_custom, recommend_program


def complete_product():
    return {"id": "p1", "inventory": 10, "buyable": True, "listing_complete": True, "evidence_refs": ["snapshot-1"]}


def costs():
    return {"price": 20, "unit_cost": 8, "fees": 2, "currency": "USD"}


def test_ads_pending_without_inventory_buyable_listing_or_financial_evidence():
    result = recommend_ads({"id": "p1"})
    assert result.status == "pending"
    assert "inventory_snapshot" in result.required_evidence
    assert "buyable_snapshot" in result.required_evidence
    assert "listing_completeness_check" in result.required_evidence
    assert "financial_inputs" in result.required_evidence
    assert result.side_effects == ()


def test_ads_not_recommended_for_known_inventory_or_listing_blocker():
    result = recommend_ads({**complete_product(), "inventory": 0, "listing_complete": False}, {"aptitude": True}, costs())
    assert result.status == "not_recommended"
    assert "inventory_unavailable" in result.blockers
    assert "listing_incomplete" in result.blockers


def test_custom_requires_real_personalization_need_and_local_eligibility():
    result = recommend_custom(complete_product(), None, costs())
    assert result.status == "pending"
    assert "personalization_need" in result.required_evidence
    assert "custom_local_eligibility" in result.required_evidence
    eligible = recommend_custom(complete_product(), True, costs(), eligibility="confirmed")
    assert eligible.status == "eligible_for_review"


def test_program_does_not_treat_other_region_or_missing_cost_as_eligible():
    result = recommend_program({"name": "A+", "eligibility": "confirmed", "local_available": False, "costs_validated": False}, complete_product(), costs())
    assert result.status == "not_recommended"
    assert "program_not_available_in_context" in result.blockers
    assert "program_costs" in result.required_evidence


def test_combined_output_is_review_only_and_deduplicates_evidence():
    result = recommend(complete_product(), metrics={"aptitude": True, "capacity": True, "evidence_refs": ["metric-1"]}, costs=costs(), personalization_need=True, custom_eligibility="confirmed", programs=[])
    assert result["side_effects"] == []
    assert result["enrollment_requested"] is False
    assert result["ads_mutation_requested"] is False
    assert {item["status"] for item in result["recommendations"]} == {"eligible_for_review"}


def test_invalid_numeric_facts_remain_pending_instead_of_becoming_eligible():
    result = recommend_ads({**complete_product(), "inventory": "10"}, {"aptitude": True, "capacity": True}, costs())
    assert result.status == "pending"
    assert "inventory_value" in result.required_evidence
    result = recommend_ads(complete_product(), {"aptitude": True, "capacity": True}, {"price": float("nan"), "unit_cost": 1, "fees": 1, "currency": "USD"})
    assert result.status == "pending"
    assert "cost_price" in result.required_evidence
    result = recommend_ads({**complete_product(), "inventory": float("inf")}, {"aptitude": "true", "capacity": True}, costs())
    assert result.status == "pending"
    assert "inventory_value" in result.required_evidence
    assert "aptitude_evidence" in result.required_evidence

