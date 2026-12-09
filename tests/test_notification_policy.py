import pytest

from team_amazon.notification_policy import NotificationPolicyError, evaluate_notification_policy


def notice(**overrides):
    value = {"notification_id": "n-1", "severity": "warning"}
    value.update(overrides)
    return value


def preference(**overrides):
    value = {"channel": "internal", "frequency": "immediate", "minimum_severity": "info"}
    value.update(overrides)
    return value


def test_internal_immediate_notification_is_eligible_without_external_setup():
    result = evaluate_notification_policy(notice(), preference(), at="12:00")
    assert result["status"] == "eligible_for_delivery"
    assert result["external_mutation"] == "not_executed"


def test_digest_and_off_preferences_are_distinct():
    digest = evaluate_notification_policy(notice(), preference(frequency="digest"), at="12:00")
    assert digest["status"] == "queued_digest"
    off = evaluate_notification_policy(notice(), preference(frequency="off"), at="12:00")
    assert off["status"] == "suppressed" and off["reason"] == "preference_off"


def test_severity_threshold_suppresses_low_priority_but_critical_bypasses_quiet_window():
    low = evaluate_notification_policy(notice(severity="info"), preference(minimum_severity="warning"), at="12:00")
    assert low["status"] == "suppressed" and low["reason"] == "below_severity_threshold"
    quiet = evaluate_notification_policy(notice(severity="warning"), preference(quiet_window={"start": "22:00", "end": "07:00"}), at="23:00")
    assert quiet["status"] == "suppressed" and quiet["reason"] == "quiet_window"
    critical = evaluate_notification_policy(notice(severity="critical"), preference(quiet_window={"start": "22:00", "end": "07:00"}), at="23:00")
    assert critical["status"] == "eligible_for_delivery"


def test_external_channel_without_configuration_or_authorization_stays_pending():
    result = evaluate_notification_policy(notice(), preference(channel="email"), at="12:00")
    assert result["status"] == "pending"
    assert set(result["missing_data"]) == {"destination_configuration", "recipient_authorization"}
    ready = evaluate_notification_policy(notice(), preference(channel="email", destination_configured=True, authorized=True), at="12:00")
    assert ready["status"] == "eligible_for_delivery"


@pytest.mark.parametrize("pref,code", [
    ({"channel": "carrier"}, "channel_invalid"),
    ({"frequency": "later"}, "frequency_invalid"),
    ({"minimum_severity": "urgent"}, "minimum_severity_invalid"),
    ({"quiet_window": {"start": "bad", "end": "07:00"}}, "quiet_start_invalid"),
])
def test_notification_policy_shapes_are_stable(pref, code):
    with pytest.raises(NotificationPolicyError, match=code):
        evaluate_notification_policy(notice(), preference(**pref), at="12:00")
