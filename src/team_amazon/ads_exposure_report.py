"""Context-bound Ads exposure comparison report (SPEC-16/46)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any


class AdsExposureReportError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AdsExposureReportError(code)
    return value.strip()


def _number(value: Any, code: str, *, allow_none: bool = False) -> Decimal | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool):
        raise AdsExposureReportError(code)
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise AdsExposureReportError(code) from None
    if not result.is_finite() or result < 0:
        raise AdsExposureReportError(code)
    return result


def _period(value: Any, code: str) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise AdsExposureReportError(code)
    start = _text(value.get("from"), code)
    end = _text(value.get("to"), code)
    try:
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
    except ValueError:
        raise AdsExposureReportError(code) from None
    if end_date < start_date:
        raise AdsExposureReportError(code)
    return {"from": start, "to": end}


def _timestamp(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise AdsExposureReportError("observed_at_invalid")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise AdsExposureReportError("observed_at_invalid") from None
    normalized = parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)
    if normalized > datetime.now(timezone.utc):
        raise AdsExposureReportError("observed_at_future")
    return value.strip()


def build_ads_exposure_report(*, report_id: str, context: Mapping[str, Any], currency: str,
                              period: Mapping[str, Any], campaigns: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate campaign observations without hiding unknown/stale components."""
    report_id = _text(report_id, "report_id_required")
    if not isinstance(context, Mapping) or not context:
        raise AdsExposureReportError("report_context_required")
    currency = _text(currency, "currency_required").upper()
    if len(currency) != 3 or not currency.isalpha():
        raise AdsExposureReportError("currency_invalid")
    period = _period(period, "period_required")
    if not isinstance(campaigns, (list, tuple)) or not campaigns:
        raise AdsExposureReportError("campaigns_required")
    normalized: list[dict[str, Any]] = []
    known_spend = Decimal("0")
    known_reserved = Decimal("0")
    unknown_ids: list[str] = []
    stale_ids: list[str] = []
    missing_source_ids: list[str] = []
    seen: set[str] = set()
    for campaign in campaigns:
        if not isinstance(campaign, Mapping):
            raise AdsExposureReportError("campaign_invalid")
        campaign_id = _text(campaign.get("campaign_id"), "campaign_id_required")
        if campaign_id in seen:
            raise AdsExposureReportError("campaign_duplicate")
        seen.add(campaign_id)
        if campaign.get("account_id") not in {None, context.get("account_id")} or campaign.get("marketplace_id") not in {None, context.get("marketplace_id")}:
            raise AdsExposureReportError("campaign_context_mismatch")
        if campaign.get("currency", currency) != currency:
            return {"status": "blocked", "reason": "currency_mismatch", "report_id": report_id,
                    "currency": currency, "campaigns": [], "available_exposure": None,
                    "external_mutation": "not_executed"}
        campaign_period = _period(campaign.get("period", period), "period_invalid")
        if campaign_period != period:
            return {"status": "blocked", "reason": "period_mismatch", "report_id": report_id,
                    "currency": currency, "campaigns": [], "available_exposure": None,
                    "external_mutation": "not_executed"}
        spend = _number(campaign.get("observed_spend"), "observed_spend_invalid", allow_none=True)
        reserved = _number(campaign.get("reserved", 0), "reserved_invalid")
        status = campaign.get("status", "unknown")
        if status not in {"current", "paused", "stale", "unknown"}:
            raise AdsExposureReportError("campaign_status_invalid")
        if spend is None or status == "unknown":
            unknown_ids.append(campaign_id)
        elif status == "stale":
            stale_ids.append(campaign_id)
        else:
            known_spend += spend
        known_reserved += reserved
        observed_at = _timestamp(campaign.get("observed_at"))
        source_ref = campaign.get("source_ref")
        if source_ref is None or not isinstance(source_ref, str) or not source_ref.strip():
            missing_source_ids.append(campaign_id)
            source_ref = None
        else:
            source_ref = source_ref.strip()
        normalized.append({"campaign_id": campaign_id, "status": status, "observed_spend": spend,
                           "reserved": reserved, "observed_at": observed_at,
                           "source_ref": source_ref})
    status = "ready" if not unknown_ids and not stale_ids and not missing_source_ids else "partial"
    return {"status": status, "report_id": report_id, "context": dict(context), "currency": currency,
            "period": dict(period), "campaigns": normalized, "known_spend": known_spend,
            "reserved": known_reserved, "unknown_campaigns": unknown_ids, "stale_campaigns": stale_ids,
            "missing_source_campaigns": missing_source_ids,
            "coverage": "complete" if status == "ready" else "partial",
            "observed_exposure": None if unknown_ids or stale_ids or missing_source_ids else known_spend + known_reserved,
            "available_exposure": None,
            "causal_claim": False, "external_mutation": "not_executed"}


__all__ = ["AdsExposureReportError", "build_ads_exposure_report"]
