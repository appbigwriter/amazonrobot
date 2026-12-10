from datetime import datetime, timedelta, timezone

import pytest

from team_amazon.ads_readiness import AdsReadinessError, assess_exposure_gate, assess_readiness, evaluate_delivery, prepare_campaign_plan
from team_amazon.exposure import build_envelope_snapshot


NOW = datetime(2026, 12, 9, tzinfo=timezone.utc)


def readiness(**overrides):
    valid_until = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    value = {
        name: {"status": "pass", "evidence_refs": [f"ev-{name}"], "checked_at": "2026-12-09T10:00:00Z",
               "valid_until": valid_until, "source_version": f"{name}-v1"}
        for name in ("catalog", "offer", "eligibility", "capacity", "finance")
    }
    value.update(overrides)
    return value


def plan_args(**overrides):
    value = {
        "readiness": readiness(), "account_id": "acct-1", "marketplace_id": "mkt-1",
        "product_ids": ["p-1"], "objective": "sales", "targeting": [{"type": "keyword", "value": "bag"}],
        "budget": {"amount": "100", "currency": "BRL", "period": "daily", "policy_ref": "policy-1"},
        "evaluation": {"window": "7d", "attribution": "ads-report", "stop_rules": ["acos_gt_40"]},
    }
    value.update(overrides)
    return value


def exposure(**overrides):
    value = {
        "scope": {"account_id": "acct-1", "marketplace_id": "mkt-1"}, "currency": "BRL",
        "period": {"from": "2026-12-01", "to": "2026-12-31"}, "limit": "500",
        "observed_spend": "100", "pending_estimates": [], "reservations": [], "safety_margin": "0",
        "calculated_at": "2026-12-09T12:00:00Z", "policy_revision": "policy-v1", "native_limit_verified": True,
    }
    value.update(overrides)
    return build_envelope_snapshot(**value)


def test_all_gates_evidenced_and_current_are_eligible_for_review():
    result = assess_readiness(readiness(), now=NOW)
    assert result["status"] == "eligible_for_review"
    assert result["external_mutation"] == "not_executed"


def test_missing_or_stale_gate_never_becomes_ready():
    result = assess_readiness(readiness(eligibility={"status": "pending", "evidence_refs": []}), now=NOW)
    assert result["status"] == "pending"
    assert "gate_pending:eligibility" in result["missing_data"]
    stale = assess_readiness(readiness(finance={**readiness()["finance"], "valid_until": "2026-12-08T10:00:00Z"}), now=NOW)
    assert stale["status"] == "pending"
    assert "gate_stale:finance" in stale["missing_data"]


def test_readiness_accepts_naive_reference_clock_as_utc():
    result = assess_readiness(readiness(), now=datetime(2026, 12, 9, 12))
    assert result["status"] == "eligible_for_review"


def test_readiness_rejects_invalid_reference_clock():
    with pytest.raises(AdsReadinessError, match="now_invalid"):
        assess_readiness(readiness(), now="2026-12-09T12:00:00Z")


def test_failed_gate_and_aggregate_limit_block_campaign_before_mutation():
    result = prepare_campaign_plan(**plan_args(readiness=readiness(offer={**readiness()["offer"], "status": "fail"}), aggregate_limit="100", existing_reserved="50"))
    assert result["status"] == "not_recommended"
    assert "gate_failed:offer" in result["blockers"]
    assert "aggregate_budget_exceeded" in result["blockers"]
    assert result["external_mutation"] == "not_executed"


def test_complete_campaign_plan_is_reviewable_with_policy_and_stop_rules():
    result = prepare_campaign_plan(**plan_args())
    assert result["status"] == "eligible_for_review"
    assert result["budget"]["amount"] == "100"
    assert result["authorization_required"] is True


def test_verified_exposure_gate_is_passed_but_campaign_still_requires_authorization():
    gate = assess_exposure_gate(exposure(), amount="100", currency="BRL")
    assert gate["status"] == "pass"
    result = prepare_campaign_plan(**plan_args(exposure_snapshot=exposure()))
    assert result["status"] == "eligible_for_review"
    assert result["exposure_gate"]["external_mutation"] == "not_executed"


def test_unknown_or_stale_exposure_keeps_campaign_pending_without_claiming_balance():
    unknown = assess_exposure_gate(exposure(observed_spend=None, observed_spend_status="unknown"), amount="100", currency="BRL")
    assert unknown["status"] == "pending" and "exposure_unknown" in unknown["missing_data"]
    stale = {**exposure(), "status": "stale", "guaranteed": False, "available_exposure": "400"}
    stale_gate = assess_exposure_gate(stale, amount="100", currency="BRL")
    assert stale_gate["status"] == "pending" and "exposure_stale" in stale_gate["missing_data"]


def test_exposure_currency_or_amount_blocks_before_campaign_review():
    currency = assess_exposure_gate(exposure(), amount="100", currency="USD")
    assert currency["status"] == "not_recommended"
    assert "exposure_currency_mismatch" in currency["blockers"]
    insufficient = assess_exposure_gate(exposure(), amount="401", currency="BRL")
    assert insufficient["status"] == "not_recommended"
    assert "exposure_insufficient" in insufficient["blockers"]


def test_campaign_plan_preserves_exposure_blockers_and_does_not_mutate():
    result = prepare_campaign_plan(**plan_args(exposure_snapshot=exposure(), budget={"amount": "401", "currency": "BRL", "period": "daily", "policy_ref": "policy-1"}))
    assert result["status"] == "not_recommended"
    assert "exposure_insufficient" in result["blockers"]
    assert result["external_mutation"] == "not_executed"


def test_incomplete_delivery_is_inconclusive_and_preserves_spend():
    result = evaluate_delivery({"spend": "20", "sales": "0", "clicks": 2, "impressions": 100, "attribution": "pending", "window_mature": False}, acos_target_pct="40")
    assert result["status"] == "inconclusive"
    assert result["decision"] == "inconclusive"
    assert result["spend"] == "20"
    assert result["acos_pct"] is None
    assert result["causal_claim"] is False


def test_mature_delivery_can_be_maintained_or_reviewed():
    result = evaluate_delivery({"spend": "20", "sales": "100", "clicks": 20, "impressions": 1000, "attribution": "confirmed", "window_mature": True}, acos_target_pct="25")
    assert result["status"] == "evaluated"
    assert result["decision"] == "maintain"
    assert result["acos_pct"] == "20.0"


@pytest.mark.parametrize("kwargs", [
    {"minimum_clicks": -1},
    {"minimum_clicks": True},
    {"minimum_clicks": "10"},
])
def test_delivery_rejects_invalid_click_threshold(kwargs):
    with pytest.raises(AdsReadinessError, match="minimum_clicks_invalid"):
        evaluate_delivery({"spend": "20", "sales": "100", "clicks": 20, "impressions": 1000,
                           "attribution": "confirmed", "window_mature": True}, **kwargs)


@pytest.mark.parametrize("field", ["clicks", "impressions"])
def test_delivery_rejects_fractional_count_metrics(field):
    metrics = {"spend": "20", "sales": "100", "clicks": 20, "impressions": 1000,
               "attribution": "confirmed", "window_mature": True}
    metrics[field] = "10.5"
    with pytest.raises(AdsReadinessError, match="delivery_metric_invalid"):
        evaluate_delivery(metrics)


@pytest.mark.parametrize("kwargs,code", [
    ({"product_ids": []}, "campaign_products_required"),
    ({"budget": {"amount": "0", "currency": "BRL", "period": "daily", "policy_ref": "p"}}, "campaign_budget_positive_required"),
    ({"evaluation": {"window": "7d", "attribution": "x", "stop_rules": []}}, "campaign_stop_rules_required"),
])
def test_campaign_contract_rejects_incomplete_shapes(kwargs, code):
    with pytest.raises(AdsReadinessError, match=code):
        prepare_campaign_plan(**plan_args(**kwargs))
