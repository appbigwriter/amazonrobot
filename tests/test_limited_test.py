import pytest

from team_amazon.limited_test import LimitedTestError, prepare_limited_test


def args(**overrides):
    value = {
        "test_id": "test-1", "account_id": "acct-1", "marketplace_id": "mkt-1", "product_id": "p-1",
        "product_readiness": {"status": "ready", "evidence_refs": ["prod-1"]},
        "economic_model": {"status": "calculated", "cost_version": "cost-v1", "evidence_refs": ["econ-1"]},
        "inventory": {"status": "observed", "units": 10}, "objective": "validate demand",
        "targeting": [{"type": "keyword", "value": "bag"}],
        "budget": {"amount": "50", "currency": "BRL", "period": "daily", "policy_ref": "policy-1"},
        "duration": "7d", "stop_rules": ["stock_below_3", "cost_above_50"],
    }
    value.update(overrides)
    return value


def test_complete_limited_test_is_reviewable_not_started():
    result = prepare_limited_test(**args())
    assert result["status"] == "eligible_for_review"
    assert result["execution_status"] == "not_started"
    assert result["authorization_required"] is True
    assert result["external_mutation"] == "not_executed"


def test_unknown_inventory_blocks_send_and_identifies_missing_confirmation():
    result = prepare_limited_test(**args(inventory={"status": "unknown"}))
    assert result["status"] == "pending"
    assert "inventory_confirmation" in result["missing_data"]


def test_zero_or_insufficient_inventory_is_not_recommended():
    zero = prepare_limited_test(**args(inventory={"status": "zero", "units": 0}))
    assert zero["status"] == "not_recommended" and "stock_zero" in zero["blockers"]
    insufficient = prepare_limited_test(**args(inventory={"status": "observed", "units": 0}))
    assert insufficient["status"] == "not_recommended" and "stock_insufficient" in insufficient["blockers"]


def test_product_or_economic_evidence_missing_stays_pending():
    result = prepare_limited_test(**args(product_readiness={"status": "pending", "evidence_refs": []},
                                         economic_model={"status": "estimated", "evidence_refs": []}))
    assert result["status"] == "pending"
    assert {"product_readiness", "product_evidence", "economic_model", "economic_version", "economic_evidence"}.issubset(result["missing_data"])


@pytest.mark.parametrize("override,code", [
    ({"targeting": []}, "targeting_required"),
    ({"stop_rules": []}, "stop_rules_required"),
    ({"budget": {"amount": "0", "currency": "BRL", "period": "daily", "policy_ref": "p"}}, "budget_amount_invalid"),
    ({"inventory": {"status": "maybe"}}, "inventory_status_invalid"),
])
def test_limited_test_shapes_are_rejected(override, code):
    with pytest.raises(LimitedTestError, match=code):
        prepare_limited_test(**args(**override))
