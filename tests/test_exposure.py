from decimal import Decimal

import pytest

from team_amazon.exposure import (ExposureError, assess_freshness, build_envelope_snapshot,
                                  consolidate_envelopes, request_containment)


def snapshot(**overrides):
    value = {
        "scope": {"account_id": "acct-1", "marketplace_id": "mkt-1"}, "currency": "USD",
        "period": {"from": "2026-12-01", "to": "2026-12-31"}, "limit": "100",
        "observed_spend": "20", "pending_estimates": [{"ref": "estimate-1", "amount": "10", "kind": "forecast"}],
        "reservations": [{"ref": "reserve-1", "amount": "5"}], "safety_margin": "10",
        "calculated_at": "2026-12-09T12:00:00Z", "policy_revision": "policy-v1",
        "native_limit_verified": True,
    }
    value.update(overrides)
    return build_envelope_snapshot(**value)


def test_envelope_formula_separates_reservations_and_estimates_without_double_counting():
    result = snapshot()
    assert result["available_exposure"] == Decimal("55")
    assert result["pending_estimate"] == Decimal("10")
    assert result["reserved"] == Decimal("5")
    assert result["status"] == "estimated" and result["guaranteed"] is False
    assert "limit - observed_spend" in result["formula"]


def test_unknown_spend_does_not_show_safe_balance():
    result = snapshot(observed_spend=None, observed_spend_status="unknown")
    assert result["status"] == "exposure_unknown"
    assert result["available_exposure"] is None
    assert result["guaranteed"] is False


def test_negative_exposure_is_visible_not_clamped():
    result = snapshot(observed_spend="150", pending_estimates=[], reservations=[])
    assert result["available_exposure"] == Decimal("-60")


def test_duplicate_component_reference_is_rejected_across_reservations_and_estimates():
    with pytest.raises(ExposureError, match="duplicate_exposure_ref"):
        snapshot(pending_estimates=[{"ref": "same", "amount": 1}], reservations=[{"ref": "same", "amount": 1}])


def test_consolidation_blocks_currency_and_unknown_exposure():
    first = snapshot()
    second = snapshot(scope={"account_id": "acct-2", "marketplace_id": "mkt-1"})
    assert consolidate_envelopes([first, second])["available_exposure"] == Decimal("110")
    foreign = snapshot(currency="BRL")
    assert consolidate_envelopes([first, foreign])["reason"] == "currency_mismatch"
    unknown = snapshot(observed_spend=None, observed_spend_status="unknown")
    assert consolidate_envelopes([first, unknown])["reason"] == "exposure_unknown"


def test_consolidation_does_not_claim_guarantee_when_native_limit_unverified():
    result = consolidate_envelopes([snapshot(native_limit_verified=False)])
    assert result["status"] == "estimated" and result["guaranteed"] is False


def test_consolidation_normalizes_currency_and_accepts_decimal_like_amounts():
    first = snapshot(currency="usd")
    second = {**snapshot(currency="USD"), "available_exposure": "10.5"}
    result = consolidate_envelopes([first, second])
    assert result["currency"] == "USD"
    assert result["available_exposure"] == Decimal("65.5")


@pytest.mark.parametrize("value,code", [
    ({"currency": "US"}, "snapshot_currency_invalid"),
    ({"period": {"from": "2026-12-31", "to": "2026-12-01"}}, "snapshot_period_invalid"),
    ({"available_exposure": "NaN"}, "snapshot_exposure_invalid"),
    ({"guaranteed": "false"}, "snapshot_guarantee_invalid"),
])
def test_consolidation_rejects_malformed_snapshot_values(value, code):
    with pytest.raises(ExposureError, match=code):
        consolidate_envelopes([{**snapshot(), **value}])


def test_consolidation_rejects_non_mapping_snapshot_instead_of_failing_during_sum():
    with pytest.raises(ExposureError, match="snapshot_invalid"):
        consolidate_envelopes([snapshot(), "not-a-snapshot"])


def test_freshness_blocks_increase_after_stale_spend_or_policy_change():
    current = assess_freshness(snapshot(), current_policy_revision="policy-v1", spend_age_seconds=60, tolerance_seconds=300)
    assert current["status"] == "current" and current["increase_blocked"] is False
    stale = assess_freshness(snapshot(), current_policy_revision="policy-v2", spend_age_seconds=301, tolerance_seconds=300)
    assert stale["status"] == "stale"
    assert set(stale["reasons"]) == {"policy_changed", "stale_spend"}
    assert stale["available_exposure"] is None


def test_freshness_blocks_unverified_native_limit_without_marking_fresh_spend_stale():
    current = assess_freshness(snapshot(native_limit_verified=False), current_policy_revision="policy-v1",
                               spend_age_seconds=60, tolerance_seconds=300)
    assert current["status"] == "current"
    assert current["increase_blocked"] is True
    assert current["reasons"] == ["native_limit_unverified"]
    assert current["containment"] == "review_policy"


def test_freshness_rejects_non_boolean_native_limit_capability():
    with pytest.raises(ExposureError, match="native_limit_verification_invalid"):
        assess_freshness({**snapshot(), "native_limit_verified": "false"},
                         current_policy_revision="policy-v1", spend_age_seconds=60,
                         tolerance_seconds=300)


def test_envelope_rejects_future_calculation_timestamp():
    with pytest.raises(ExposureError, match="calculated_at_future"):
        snapshot(calculated_at="2099-01-01T00:00:00Z")


def test_containment_is_proposal_only_and_unknown_exposure_stays_review():
    assert request_containment(snapshot(), actor_id="operator-1", authorized=False)["reason"] == "authorization_required"
    proposed = request_containment(snapshot(), actor_id="operator-1", authorized=True)
    assert proposed["status"] == "proposed" and proposed["executed"] is False
    unknown = request_containment(snapshot(observed_spend=None, observed_spend_status="unknown"), actor_id="operator-1", authorized=True)
    assert unknown["reason"] == "exposure_unknown" and unknown["executed"] is False


@pytest.mark.parametrize("override,code", [
    ({"currency": "US"}, "currency_invalid"),
    ({"limit": "NaN"}, "limit_invalid"),
    ({"observed_spend": None, "observed_spend_status": "known"}, "status_mismatch"),
])
def test_envelope_rejects_invalid_or_ambiguous_values(override, code):
    with pytest.raises(ExposureError, match=code):
        snapshot(**override)
