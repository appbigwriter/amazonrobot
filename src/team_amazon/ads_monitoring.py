"""Read-only Ads spend monitoring and adjustment guardrails (SPEC-16/34/46)."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any


class AdsMonitoringError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AdsMonitoringError(code)
    return value.strip()


def _number(value: Any, code: str, *, allow_none: bool = False) -> Decimal | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool):
        raise AdsMonitoringError(code)
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise AdsMonitoringError(code) from None
    if not result.is_finite() or result < 0:
        raise AdsMonitoringError(code)
    return result


def _instant(value: Any, code: str) -> datetime:
    text = _text(value, code)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise AdsMonitoringError(f"{code}_invalid") from None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _reference_now(value: Any) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if not isinstance(value, datetime):
        raise AdsMonitoringError("now_invalid")
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def monitor_ads_budget(*, scope: Mapping[str, Any], currency: str, observed_spend: Any,
                       observed_at: str | None, limit: Any, reserved: Any,
                       tolerance_seconds: int, now: datetime | None = None,
                       policy_revision: str, current_policy_revision: str,
                       native_limit_verified: bool | None = None) -> dict[str, Any]:
    """Return a conservative monitoring state; no pause or budget mutation occurs."""
    if not isinstance(scope, Mapping) or not scope:
        raise AdsMonitoringError("scope_required")
    currency = _text(currency, "currency_required").upper()
    if len(currency) != 3 or not currency.isalpha():
        raise AdsMonitoringError("currency_invalid")
    limit_value = _number(limit, "limit_invalid")
    reserved_value = _number(reserved, "reserved_invalid")
    spend = _number(observed_spend, "observed_spend_invalid", allow_none=True)
    if isinstance(tolerance_seconds, bool) or not isinstance(tolerance_seconds, int) or tolerance_seconds < 0:
        raise AdsMonitoringError("tolerance_invalid")
    if native_limit_verified is not None and not isinstance(native_limit_verified, bool):
        raise AdsMonitoringError("native_limit_verification_invalid")
    now = _reference_now(now)
    reasons: list[str] = []
    if policy_revision != current_policy_revision:
        reasons.append("policy_changed")
    if spend is None or observed_at is None:
        reasons.append("spend_unknown")
    else:
        timestamp = _instant(observed_at, "observed_at")
        if timestamp > now:
            raise AdsMonitoringError("observed_at_future")
        if (now - timestamp).total_seconds() > tolerance_seconds:
            reasons.append("spend_stale")
    if spend is not None and spend + reserved_value >= limit_value:
        reasons.append("budget_limit_reached")
    if native_limit_verified is False:
        reasons.append("native_limit_unverified")
    freshness_reasons = {"policy_changed", "spend_unknown", "spend_stale"}
    status = "paused" if "budget_limit_reached" in reasons else "stale" if any(reason in freshness_reasons for reason in reasons) else "current"
    remaining = None if spend is None else limit_value - spend - reserved_value
    increase_blocked = bool(reasons)
    return {"status": status, "scope": dict(scope), "currency": currency,
            "observed_spend": spend, "reserved": reserved_value, "limit": limit_value,
            "remaining_exposure": remaining, "policy_revision": policy_revision,
            "reasons": list(dict.fromkeys(reasons)), "increase_blocked": increase_blocked,
            "containment": "propose_authorized_review" if increase_blocked else "none",
            "external_mutation": "not_executed"}


def assess_ads_adjustment(monitor: Mapping[str, Any], *, increase: Any,
                          authorization_ref: str | None = None) -> dict[str, Any]:
    """Gate a proposed increase against current monitor state and authorization."""
    if not isinstance(monitor, Mapping):
        raise AdsMonitoringError("monitor_required")
    increase_value = _number(increase, "increase_invalid")
    if monitor.get("increase_blocked") is True and increase_value > 0:
        return {"status": "blocked", "reason": "monitor_guardrail", "increase": increase_value,
                "reasons": list(monitor.get("reasons", [])), "external_mutation": "not_executed"}
    remaining = monitor.get("remaining_exposure")
    if remaining is None:
        return {"status": "pending", "reason": "exposure_unknown", "increase": increase_value,
                "external_mutation": "not_executed"}
    remaining_value = _number(remaining, "remaining_invalid")
    if increase_value > remaining_value:
        return {"status": "blocked", "reason": "aggregate_limit_exceeded", "increase": increase_value,
                "remaining_exposure": remaining_value, "external_mutation": "not_executed"}
    if not authorization_ref:
        return {"status": "pending", "reason": "authorization_required", "increase": increase_value,
                "remaining_exposure": remaining_value, "external_mutation": "not_executed"}
    return {"status": "eligible_for_review", "increase": increase_value,
            "remaining_exposure": remaining_value, "authorization_ref": _text(authorization_ref, "authorization_ref_invalid"),
            "execution_status": "not_started", "external_mutation": "not_executed"}


__all__ = ["AdsMonitoringError", "monitor_ads_budget", "assess_ads_adjustment"]
