"""Local notification preference policy evaluation (SPEC-24 US-24-03/04)."""

from __future__ import annotations

from datetime import datetime
from typing import Any


class NotificationPolicyError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_LEVEL = {"info": 1, "notice": 2, "warning": 3, "critical": 4}
_FREQUENCIES = {"immediate", "digest", "off"}
_CHANNELS = {"internal", "email", "sms", "webhook"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise NotificationPolicyError(code)
    return value.strip()


def _minute(value: Any, code: str) -> int:
    text = _text(value, code)
    try:
        parsed = datetime.strptime(text, "%H:%M")
    except ValueError:
        raise NotificationPolicyError(f"{code}_invalid") from None
    return parsed.hour * 60 + parsed.minute


def evaluate_notification_policy(notification: dict[str, Any], preference: dict[str, Any], *, at: str) -> dict[str, Any]:
    """Evaluate delivery policy; return a decision, never send a message."""
    if not isinstance(notification, dict) or not isinstance(preference, dict):
        raise NotificationPolicyError("policy_inputs_required")
    severity = notification.get("severity")
    if severity not in _LEVEL:
        raise NotificationPolicyError("severity_invalid")
    channel = preference.get("channel", "internal")
    if channel not in _CHANNELS:
        raise NotificationPolicyError("channel_invalid")
    frequency = preference.get("frequency", "immediate")
    if frequency not in _FREQUENCIES:
        raise NotificationPolicyError("frequency_invalid")
    threshold = preference.get("minimum_severity", "info")
    if threshold not in _LEVEL:
        raise NotificationPolicyError("minimum_severity_invalid")
    at_minute = _minute(at, "at")
    missing: list[str] = []
    if _LEVEL[severity] < _LEVEL[threshold]:
        return {"status": "suppressed", "reason": "below_severity_threshold", "channel": channel,
                "frequency": frequency, "external_mutation": "not_executed"}
    if frequency == "off":
        return {"status": "suppressed", "reason": "preference_off", "channel": channel,
                "frequency": frequency, "external_mutation": "not_executed"}
    window = preference.get("quiet_window")
    if window is not None:
        if not isinstance(window, dict) or "start" not in window or "end" not in window:
            raise NotificationPolicyError("quiet_window_invalid")
        start = _minute(window["start"], "quiet_start")
        end = _minute(window["end"], "quiet_end")
        inside = at_minute >= start and at_minute < end if start <= end else at_minute >= start or at_minute < end
        if inside and severity != "critical":
            return {"status": "suppressed", "reason": "quiet_window", "channel": channel,
                    "frequency": frequency, "external_mutation": "not_executed"}
    if channel != "internal":
        if preference.get("destination_configured") is not True:
            missing.append("destination_configuration")
        if preference.get("authorized") is not True:
            missing.append("recipient_authorization")
    if missing:
        return {"status": "pending", "reason": "channel_not_ready", "missing_data": missing,
                "channel": channel, "frequency": frequency, "external_mutation": "not_executed"}
    status = "queued_digest" if frequency == "digest" else "eligible_for_delivery"
    return {"status": status, "channel": channel, "frequency": frequency,
            "notification_id": notification.get("notification_id"), "external_mutation": "not_executed"}


__all__ = ["NotificationPolicyError", "evaluate_notification_policy"]
