from datetime import datetime, timezone

import pytest

from team_amazon.ads_readiness import AdsReadinessError, assess_readiness, evaluate_delivery, prepare_campaign_plan


NOW = datetime(2026, 12, 9, tzinfo=timezone.utc)


def readiness(**overrides):
    value = {
        name: {"status": "pass", "evidence_refs": [f"ev-{name}"], "checked_at": "2026-12-09T10:00:00Z",
               "valid_until": "2026-12-10T10:00:00Z", "source_version": f"{name}-v1"}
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


@pytest.mark.parametrize("kwargs,code", [
    ({"product_ids": []}, "campaign_products_required"),
    ({"budget": {"amount": "0", "currency": "BRL", "period": "daily", "policy_ref": "p"}}, "campaign_budget_positive_required"),
    ({"evaluation": {"window": "7d", "attribution": "x", "stop_rules": []}}, "campaign_stop_rules_required"),
])
def test_campaign_contract_rejects_incomplete_shapes(kwargs, code):
    with pytest.raises(AdsReadinessError, match=code):
        prepare_campaign_plan(**plan_args(**kwargs))
