from datetime import datetime, timedelta, timezone

import pytest

from team_amazon.ads_monitoring import AdsMonitoringError, assess_ads_adjustment, monitor_ads_budget


NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
SCOPE = {"account_id": "acct-1", "marketplace_id": "mkt-1"}


def monitor(**overrides):
    value = {"scope": SCOPE, "currency": "BRL", "observed_spend": "20", "observed_at": "2026-12-09T11:59:00Z",
             "limit": "100", "reserved": "10", "tolerance_seconds": 300, "now": NOW,
             "policy_revision": "policy-v1", "current_policy_revision": "policy-v1"}
    value.update(overrides)
    return monitor_ads_budget(**value)


def test_current_budget_separates_spend_and_reservation():
    result = monitor()
    assert result["status"] == "current"
    assert result["remaining_exposure"] == 70
    assert result["increase_blocked"] is False
    assert result["external_mutation"] == "not_executed"


def test_stale_or_unknown_spend_blocks_increase_and_proposes_review():
    stale = monitor(observed_at="2026-12-09T10:00:00Z")
    assert stale["status"] == "stale" and "spend_stale" in stale["reasons"]
    assert stale["increase_blocked"] is True
    unknown = monitor(observed_spend=None, observed_at=None)
    assert unknown["status"] == "stale" and "spend_unknown" in unknown["reasons"]
    assert unknown["remaining_exposure"] is None


def test_limit_and_policy_change_are_explicit():
    reached = monitor(observed_spend="90")
    assert reached["status"] == "paused" and "budget_limit_reached" in reached["reasons"]
    changed = monitor(current_policy_revision="policy-v2")
    assert changed["status"] == "stale" and "policy_changed" in changed["reasons"]


def test_unverified_native_limit_blocks_increase_without_marking_fresh_spend_stale():
    result = monitor(native_limit_verified=False)
    assert result["status"] == "current"
    assert result["increase_blocked"] is True
    assert "native_limit_unverified" in result["reasons"]
    assert result["containment"] == "propose_authorized_review"


def test_future_spend_reading_is_rejected_fail_closed():
    with pytest.raises(AdsMonitoringError, match="observed_at_future"):
        monitor(observed_at=(NOW + timedelta(seconds=1)).isoformat(), now=NOW)


def test_naive_reference_clock_is_interpreted_as_utc_without_type_error():
    result = monitor(now=datetime(2026, 12, 9, 12), observed_at="2026-12-09T08:59:00-03:00")
    assert result["status"] == "current"


def test_reference_clock_rejects_non_datetime_values():
    with pytest.raises(AdsMonitoringError, match="now_invalid"):
        monitor(now="2026-12-09T12:00:00Z")


def test_adjustment_requires_guardrail_and_authorization():
    current = monitor()
    assert assess_ads_adjustment(current, increase="10")["reason"] == "authorization_required"
    approved = assess_ads_adjustment(current, increase="10", authorization_ref="auth-1")
    assert approved["status"] == "eligible_for_review" and approved["execution_status"] == "not_started"
    stale = assess_ads_adjustment(monitor(observed_at="2026-12-09T10:00:00Z"), increase="1", authorization_ref="auth-1")
    assert stale["status"] == "blocked" and stale["reason"] == "monitor_guardrail"


def test_adjustment_exceeding_remaining_is_blocked():
    result = assess_ads_adjustment(monitor(), increase="71", authorization_ref="auth-1")
    assert result["status"] == "blocked" and result["reason"] == "aggregate_limit_exceeded"


@pytest.mark.parametrize("override,code", [
    ({"scope": {}}, "scope_required"),
    ({"limit": "NaN"}, "limit_invalid"),
    ({"tolerance_seconds": -1}, "tolerance_invalid"),
    ({"observed_at": "later"}, "observed_at_invalid"),
    ({"native_limit_verified": "no"}, "native_limit_verification_invalid"),
])
def test_monitor_contract_rejects_invalid_shapes(override, code):
    with pytest.raises(AdsMonitoringError, match=code):
        monitor(**override)
