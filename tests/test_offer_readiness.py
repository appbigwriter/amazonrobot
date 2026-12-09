import pytest

from team_amazon.offer_readiness import OfferReadinessError, assess_offer, compare_logistics, propose_operational_limits


def offer(**overrides):
    value = {
        "offer_id": "offer-1", "marketplace_id": "mkt-1", "observed_at": "2026-12-09T12:00:00Z",
        "availability": "available", "stock": {"status": "observed", "units": 10},
        "capacity": {"units_per_period": 8, "period": "day", "source_ref": "cap-1"},
        "delivery_context": {"region": "BR-SP", "shipping_cost": "12.00", "promise": "3d"},
    }
    value.update(overrides)
    return value


def test_complete_offer_separates_observed_stock_capacity_and_delivery():
    result = assess_offer(offer())
    assert result["status"] == "ready"
    assert result["stock"]["units"] == 10
    assert result["capacity"]["units_per_period"] == 8
    assert result["external_mutation"] == "not_executed"


def test_stock_zero_is_constraint_but_unknown_stock_is_pending():
    zero = assess_offer(offer(stock={"status": "zero", "units": 0}))
    assert zero["status"] == "constrained" and "stock_zero" in zero["constraints"]
    unknown = assess_offer(offer(stock={"status": "unknown", "units": None}))
    assert unknown["status"] == "pending" and "stock_unknown" in unknown["missing_data"]


def test_missing_capacity_or_delivery_data_never_becomes_unlimited_or_ready():
    result = assess_offer(offer(capacity=None, delivery_context={"region": "BR-SP"}))
    assert result["status"] == "pending"
    assert {"capacity", "shipping_cost", "delivery_promise"}.issubset(result["missing_data"])


def test_unavailable_offer_is_not_recommended():
    result = assess_offer(offer(availability="unavailable"))
    assert result["status"] == "not_recommended"


def test_operational_limits_keep_stock_and_capacity_separate():
    result = propose_operational_limits(assess_offer(offer()), demand_units=9)
    assert result["status"] == "constrained"
    assert result["limits"]["binding"] == "capacity"
    pending = propose_operational_limits(assess_offer(offer(stock={"status": "unknown"})), demand_units=1)
    assert pending["status"] == "pending"


def test_logistics_comparison_excludes_custom_incompatible_mode():
    result = compare_logistics([
        {"id": "fbm", "mode": "merchant", "shipping_cost": 10, "promise_days": 3, "source_ref": "log-1", "compatible_with_custom": False},
        {"id": "manual", "mode": "manual", "shipping_cost": 15, "promise_days": 5, "source_ref": "log-2", "compatible_with_custom": True},
    ], personalization_required=True)
    assert result["status"] == "ready"
    assert result["options"][0]["status"] == "excluded"
    assert result["recommended_option_id"] == "manual"


def test_logistics_missing_cost_or_source_stays_pending():
    result = compare_logistics([{"id": "x", "mode": "x", "shipping_cost": None, "promise_days": 4, "source_ref": None}])
    assert result["status"] == "pending"
    assert {"shipping_cost:x", "source:x"}.issubset(result["missing_data"])


def test_one_incomplete_logistics_option_does_not_poison_other_option():
    result = compare_logistics([
        {"id": "unknown", "mode": "x", "shipping_cost": None, "promise_days": 4, "source_ref": None},
        {"id": "known", "mode": "x", "shipping_cost": 10, "promise_days": 3, "source_ref": "log-2"},
    ])
    assert result["options"][0]["status"] == "pending"
    assert result["options"][1]["status"] == "available"
    assert result["recommended_option_id"] == "known"


@pytest.mark.parametrize("override,code", [
    ({"offer_id": ""}, "offer_id_required"),
    ({"availability": "maybe"}, "availability_invalid"),
    ({"stock": {"status": "zero", "units": 1}}, "zero_stock_value_invalid"),
])
def test_offer_shapes_are_rejected_with_stable_codes(override, code):
    with pytest.raises(OfferReadinessError, match=code):
        assess_offer(offer(**override))
