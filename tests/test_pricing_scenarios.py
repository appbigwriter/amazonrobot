import pytest

from team_amazon.pricing_scenarios import PricingScenarioError, propose_price_limit, simulate_price_scenarios


def economics(**overrides):
    value = {"price": "100", "unit_cost": "40", "fees": "10", "shipping": "5", "taxes": "5", "packaging": "2",
             "currency": "BRL", "observed_on": "2026-12-09", "unit": "per_item"}
    value.update(overrides)
    return value


def test_price_and_discount_scenarios_are_reproducible_with_declared_ads():
    result = simulate_price_scenarios(economics(), [
        {"id": "base", "price": "100", "ads_spend": "10"},
        {"id": "promo", "discount_pct": "10", "ads_spend": "10"},
    ], cost_version="cost-v1", evidence_refs=["econ-1"])
    assert result["status"] == "ready_for_review"
    assert result["scenarios"][0]["unit_contribution"] == "38"
    assert result["scenarios"][1]["price"] == "90.0"
    assert result["scenarios"][1]["contribution_after_ads"] == "18.0"
    assert result["authorization_required"] is True


def test_ads_spend_missing_is_not_inferred_as_zero():
    result = simulate_price_scenarios(economics(), [{"id": "base", "price": "100"}], cost_version="cost-v1", evidence_refs=["econ-1"])
    assert result["status"] == "pending"
    assert "ads_spend:base" in result["missing_data"]
    assert result["scenarios"][0]["contribution_after_ads"] is None


def test_missing_evidence_keeps_scenarios_pending():
    result = simulate_price_scenarios(economics(), [{"id": "base", "price": "100", "ads_spend": "0"}], cost_version="cost-v1", evidence_refs=[])
    assert result["status"] == "pending" and result["missing_data"] == ["evidence_refs"]


def test_price_limit_requires_complete_scenarios_and_explicit_threshold():
    incomplete = simulate_price_scenarios(economics(), [{"id": "base", "price": "100"}], cost_version="cost-v1", evidence_refs=["e-1"])
    assert propose_price_limit(incomplete, minimum_contribution="10")["status"] == "pending"
    complete = simulate_price_scenarios(economics(), [{"id": "base", "price": "100", "ads_spend": "10"}], cost_version="cost-v1", evidence_refs=["e-1"])
    limit = propose_price_limit(complete, minimum_contribution="20")
    assert limit["status"] == "ready_for_review" and limit["limit"]["price"] == "100"
    assert limit["approval_required"] is True


def test_no_scenario_meets_threshold_is_inconclusive():
    complete = simulate_price_scenarios(economics(), [{"id": "base", "price": "100", "ads_spend": "50"}], cost_version="cost-v1", evidence_refs=["e-1"])
    result = propose_price_limit(complete, minimum_contribution="30")
    assert result["status"] == "inconclusive" and result["limit"] is None


@pytest.mark.parametrize("payload,reason", [
    ({"status": "ready_for_review", "currency": "BRL", "scenarios": [{"id": "x", "price": "100", "contribution_after_ads": "oops", "currency": "BRL"}]}, "scenarios_invalid"),
    ({"status": "ready_for_review", "currency": "BRL", "scenarios": [{"id": "x", "price": "100", "contribution_after_ads": "20", "currency": "USD"}]}, "scenarios_currency_mismatch"),
    ({"status": "ready_for_review", "currency": "BRL", "scenarios": [None]}, "scenarios_invalid"),
])
def test_price_limit_fails_closed_for_invalid_review_payloads(payload, reason):
    result = propose_price_limit(payload, minimum_contribution="10")
    assert result == {"status": "pending", "reason": reason, "limit": None, "external_mutation": "not_executed"}


@pytest.mark.parametrize("scenario,code", [
    ({"id": "x"}, "scenario_price_or_discount_required"),
    ({"id": "x", "price": "100", "discount_pct": "10"}, "scenario_price_discount_conflict"),
    ({"id": "x", "discount_pct": "101", "ads_spend": "0"}, "discount_pct_invalid"),
    ({"id": "x", "price": "100", "ads_spend": "NaN"}, "ads_spend_invalid"),
])
def test_scenario_contract_rejects_ambiguous_values(scenario, code):
    with pytest.raises(PricingScenarioError, match=code):
        simulate_price_scenarios(economics(), [scenario], cost_version="cost-v1", evidence_refs=["e-1"])
