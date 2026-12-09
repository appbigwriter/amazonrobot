"""Budget envelope and Ads exposure contracts (SPEC-46).

The calculations are intentionally conservative and local.  A snapshot is an
observation/proposal, never an authorization to spend, pause, or mutate Ads.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any


class ExposureError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ExposureError(code)
    return value.strip()


def _calculation_timestamp(value: Any) -> str:
    text = _text(value, "calculated_at_required")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ExposureError("calculated_at_invalid") from None
    normalized = parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)
    if normalized > datetime.now(timezone.utc):
        raise ExposureError("calculated_at_future")
    return text


def _number(value: Any, code: str, *, allow_none: bool = False) -> Decimal | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool):
        raise ExposureError(code)
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ExposureError(code) from None
    if not number.is_finite() or number < 0:
        raise ExposureError(code)
    return number


def _component_refs(value: Sequence[Mapping[str, Any]] | None, code: str) -> tuple[dict[str, Any], Decimal]:
    if value is None:
        return (), Decimal("0")
    if not isinstance(value, (list, tuple)):
        raise ExposureError(code)
    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    total = Decimal("0")
    for item in value:
        if not isinstance(item, Mapping):
            raise ExposureError(code)
        ref = _text(item.get("ref"), f"{code}_ref_required")
        if ref in seen:
            raise ExposureError("duplicate_exposure_ref")
        seen.add(ref)
        amount = _number(item.get("amount"), f"{code}_amount_invalid")
        normalized.append({"ref": ref, "amount": amount, "kind": item.get("kind", "observed")})
        total += amount
    return tuple(normalized), total


def build_envelope_snapshot(*, scope: Mapping[str, Any], currency: str, period: Mapping[str, Any],
                            limit: Decimal | int | str, observed_spend: Decimal | int | str | None,
                            pending_estimates: Sequence[Mapping[str, Any]] | None = None,
                            reservations: Sequence[Mapping[str, Any]] | None = None,
                            safety_margin: Decimal | int | str = 0, calculated_at: str,
                            policy_revision: str, observed_spend_status: str = "known",
                            native_limit_verified: bool = False) -> dict[str, Any]:
    """Calculate a conservative envelope while retaining component provenance."""
    if not isinstance(scope, Mapping) or not scope:
        raise ExposureError("scope_required")
    if not isinstance(period, Mapping) or not period.get("from") or not period.get("to"):
        raise ExposureError("period_required")
    currency = _text(currency, "currency_required").upper()
    if len(currency) != 3 or not currency.isalpha():
        raise ExposureError("currency_invalid")
    limit_value = _number(limit, "limit_invalid")
    spend = _number(observed_spend, "observed_spend_invalid", allow_none=True)
    margin = _number(safety_margin, "safety_margin_invalid")
    if observed_spend_status not in {"known", "estimated", "unknown"}:
        raise ExposureError("observed_spend_status_invalid")
    if spend is None and observed_spend_status != "unknown":
        raise ExposureError("observed_spend_status_mismatch")
    reservation_items, reserved = _component_refs(reservations, "reservations_invalid")
    pending_items, pending = _component_refs(pending_estimates, "pending_estimates_invalid")
    refs = {item["ref"] for item in reservation_items}
    if refs.intersection(item["ref"] for item in pending_items):
        raise ExposureError("duplicate_exposure_ref")
    calculated = None if spend is None else limit_value - spend - reserved - pending - margin
    # A negative value is useful evidence of excess exposure; never clamp it.
    status = "exposure_unknown" if spend is None else "estimated" if pending or observed_spend_status == "estimated" or not native_limit_verified else "known"
    guaranteed = bool(spend is not None and status == "known" and native_limit_verified)
    return {"scope": dict(scope), "currency": currency, "period": dict(period),
            "limit": limit_value, "observed_spend": spend, "observed_spend_status": observed_spend_status,
            "pending_estimates": list(pending_items), "pending_estimate": pending,
            "reservations": list(reservation_items), "reserved": reserved, "safety_margin": margin,
            "available_exposure": calculated, "status": status, "guaranteed": guaranteed,
            "native_limit_verified": bool(native_limit_verified), "calculated_at": _calculation_timestamp(calculated_at),
            "policy_revision": _text(policy_revision, "policy_revision_required"),
            "formula": "limit - observed_spend - reservations - pending_estimate - safety_margin",
            "reason_codes": ["exposure_unknown"] if spend is None else (["native_limit_unverified"] if not native_limit_verified else [])}


def consolidate_envelopes(snapshots: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Consolidate only compatible snapshots; currency/period mismatches block."""
    if not isinstance(snapshots, (list, tuple)) or not snapshots:
        raise ExposureError("snapshots_required")
    if any(not isinstance(item, Mapping) for item in snapshots):
        raise ExposureError("snapshot_invalid")

    def normalized_currency(item: Mapping[str, Any]) -> str:
        value = item.get("currency")
        if not isinstance(value, str) or len(value.strip()) != 3 or not value.strip().isalpha():
            raise ExposureError("snapshot_currency_invalid")
        return value.strip().upper()

    def normalized_period(item: Mapping[str, Any]) -> tuple[str, str]:
        value = item.get("period")
        if not isinstance(value, Mapping):
            raise ExposureError("snapshot_period_invalid")
        start = value.get("from")
        end = value.get("to")
        if not isinstance(start, str) or not isinstance(end, str):
            raise ExposureError("snapshot_period_invalid")
        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)
        except ValueError:
            raise ExposureError("snapshot_period_invalid") from None
        if end_date < start_date:
            raise ExposureError("snapshot_period_invalid")
        return start, end

    def exposure_amount(item: Mapping[str, Any]) -> Decimal | None:
        value = item.get("available_exposure")
        if value is None:
            return None
        if isinstance(value, bool):
            raise ExposureError("snapshot_exposure_invalid")
        try:
            amount = value if isinstance(value, Decimal) else Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise ExposureError("snapshot_exposure_invalid") from None
        if not amount.is_finite():
            raise ExposureError("snapshot_exposure_invalid")
        return amount

    def guaranteed_flag(item: Mapping[str, Any]) -> bool:
        value = item.get("guaranteed", False)
        if not isinstance(value, bool):
            raise ExposureError("snapshot_guarantee_invalid")
        return value

    currencies = {normalized_currency(item) for item in snapshots}
    periods = {normalized_period(item) for item in snapshots}
    if len(currencies) != 1:
        return {"status": "blocked", "reason": "currency_mismatch", "available_exposure": None}
    if len(periods) != 1:
        return {"status": "blocked", "reason": "period_mismatch", "available_exposure": None}
    amounts = [exposure_amount(item) for item in snapshots]
    guarantees = [guaranteed_flag(item) for item in snapshots]
    if any(amount is None for amount in amounts):
        return {"status": "blocked", "reason": "exposure_unknown", "available_exposure": None, "currency": next(iter(currencies))}
    total = sum((amount for amount in amounts if amount is not None), Decimal("0"))
    return {"status": "estimated" if any(not value for value in guarantees) else "known",
            "currency": next(iter(currencies)), "period": snapshots[0].get("period"),
            "available_exposure": total, "guaranteed": all(guarantees)}


def assess_freshness(snapshot: Mapping[str, Any], *, current_policy_revision: str,
                     spend_age_seconds: int | None, tolerance_seconds: int) -> dict[str, Any]:
    """Mark stale data and policy changes without inventing a balance."""
    if not isinstance(snapshot, Mapping):
        raise ExposureError("snapshot_required")
    if "native_limit_verified" in snapshot and not isinstance(snapshot.get("native_limit_verified"), bool):
        raise ExposureError("native_limit_verification_invalid")
    if not isinstance(tolerance_seconds, int) or isinstance(tolerance_seconds, bool) or tolerance_seconds < 0:
        raise ExposureError("tolerance_invalid")
    reasons: list[str] = []
    if snapshot.get("policy_revision") != current_policy_revision:
        reasons.append("policy_changed")
    if spend_age_seconds is None:
        reasons.append("spend_age_unknown")
    elif not isinstance(spend_age_seconds, int) or isinstance(spend_age_seconds, bool) or spend_age_seconds < 0:
        raise ExposureError("spend_age_invalid")
    elif spend_age_seconds > tolerance_seconds:
        reasons.append("stale_spend")
    if snapshot.get("native_limit_verified") is False:
        reasons.append("native_limit_unverified")
    freshness_reasons = {"policy_changed", "spend_age_unknown", "stale_spend"}
    stale = any(reason in freshness_reasons for reason in reasons)
    return {"status": "stale" if stale else "current", "reasons": reasons,
            "available_exposure": None if stale else snapshot.get("available_exposure"),
            "increase_blocked": bool(reasons), "containment": "review_policy" if reasons else "none"}


def request_containment(snapshot: Mapping[str, Any], *, actor_id: str, authorized: bool) -> dict[str, Any]:
    """Prepare a containment proposal; no campaign mutation is performed."""
    actor_id = _text(actor_id, "actor_required")
    if not isinstance(snapshot, Mapping):
        raise ExposureError("snapshot_required")
    if not authorized:
        return {"status": "review", "reason": "authorization_required", "actor_id": actor_id, "executed": False}
    if snapshot.get("status") == "exposure_unknown" or snapshot.get("available_exposure") is None:
        return {"status": "review", "reason": "exposure_unknown", "actor_id": actor_id, "executed": False}
    return {"status": "proposed", "reason": "authorized_review_required", "actor_id": actor_id,
            "scope": snapshot.get("scope"), "executed": False, "external_mutation": "not_executed"}


__all__ = ["ExposureError", "build_envelope_snapshot", "consolidate_envelopes", "assess_freshness", "request_containment"]
