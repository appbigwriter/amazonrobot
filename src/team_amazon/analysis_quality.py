"""Quality, baseline and attribution-safe analysis contracts (SPEC-35)."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime, timezone
import math
from typing import Any


class AnalysisQualityError(ValueError):
    """Stable local contract error; no causal or commercial claim is implied."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AnalysisQualityError(code)
    return value.strip()


def _optional_scope(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise AnalysisQualityError("scope_invalid")
    return value.strip() or None


def _optional_currency(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or len(value.strip()) != 3 or not value.strip().isupper():
        raise AnalysisQualityError("currency_invalid")
    return value.strip()


def _refs(value: Any, code: str = "metric_refs_invalid") -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise AnalysisQualityError(code)
    refs: list[str] = []
    items = sorted(value, key=str) if isinstance(value, set) else value
    for ref in items:
        if not isinstance(ref, str) or not ref.strip():
            raise AnalysisQualityError(code)
        clean = ref.strip()
        if clean not in refs:
            refs.append(clean)
    return refs


def _validate_observed_at(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise AnalysisQualityError("observed_at_invalid")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise AnalysisQualityError("observed_at_invalid") from None
    normalized = parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    if normalized > datetime.now(timezone.utc):
        raise AnalysisQualityError("observed_at_future")


def _period_boundary(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
        except ValueError:
            raise AnalysisQualityError("baseline_period_invalid") from None


def _finite_value(value: Any) -> None:
    """Validate an observed numeric value without imposing a sign.

    Some valid metrics (for example contribution or deltas) may be negative,
    so this check is intentionally less restrictive than the non-negative
    input contracts used by spend/revenue calculations.
    """
    if isinstance(value, bool):
        raise AnalysisQualityError("observation_value_invalid")
    try:
        finite = math.isfinite(value)
    except (TypeError, ValueError, OverflowError):
        raise AnalysisQualityError("observation_value_invalid") from None
    if not finite:
        raise AnalysisQualityError("observation_value_invalid")


def assess_series_quality(observations: list[Mapping[str, Any]], *, require_compatible_period: bool = True) -> dict[str, Any]:
    """Check metadata before allowing an aggregate or period comparison.

    A same-period series must not silently mix windows. Pairwise reports may
    intentionally provide a baseline and a current window, so callers can
    disable only this one constraint while retaining all value/context checks.
    """
    if not isinstance(observations, list) or not observations:
        raise AnalysisQualityError("observations_required")
    if not isinstance(require_compatible_period, bool):
        raise AnalysisQualityError("period_compatibility_invalid")
    missing: list[str] = []
    metric_ids: set[str] = set()
    scopes: set[str] = set()
    periods: set[str] = set()
    currencies: set[str] = set()
    missing_currency = False
    source_refs: set[str] = set()
    observed_at: set[str] = set()
    observation_keys: set[tuple[str, str, str, str, str]] = set()
    observation_versions: dict[tuple[str, str, str, str], set[str]] = {}
    statuses: list[str] = []
    refs: list[str] = []
    for index, item in enumerate(observations):
        if not isinstance(item, Mapping):
            raise AnalysisQualityError("observation_invalid")
        prefix = f"observation:{index}"
        for field in ("metric_id", "scope", "period", "source_ref", "observed_at"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                missing.append(f"{prefix}:{field}")
        if isinstance(item.get("metric_id"), str) and item["metric_id"].strip():
            metric_ids.add(item["metric_id"].strip())
        if isinstance(item.get("period"), str) and item["period"].strip():
            periods.add(item["period"].strip())
        if isinstance(item.get("source_ref"), str) and item["source_ref"].strip():
            source_refs.add(item["source_ref"].strip())
        if isinstance(item.get("observed_at"), str) and item["observed_at"].strip():
            _validate_observed_at(item["observed_at"])
            observed_at.add(item["observed_at"].strip())
        if item.get("value") is not None:
            _finite_value(item["value"])
        status = item.get("status", "missing")
        if isinstance(status, str):
            status = status.strip()
        if not isinstance(status, str) or status not in {"available", "missing", "stale", "partial", "estimated", "not_calculable"}:
            raise AnalysisQualityError("observation_status_invalid")
        statuses.append(status)
        if isinstance(item.get("scope"), str) and item["scope"].strip():
            scopes.add(item["scope"].strip())
        if item.get("currency") is not None:
            currency = item["currency"]
            if not isinstance(currency, str) or len(currency.strip()) != 3 or not currency.strip().isupper():
                raise AnalysisQualityError("currency_invalid")
            currencies.add(currency.strip())
        else:
            missing_currency = True
        refs.extend(_refs(item.get("evidence_refs"), "evidence_refs_invalid"))
        if all(isinstance(item.get(field), str) and item[field].strip()
               for field in ("metric_id", "scope", "period", "source_ref", "observed_at")):
            base_key = tuple(item[field].strip() for field in ("metric_id", "scope", "period", "source_ref"))
            observed_value = item["observed_at"].strip()
            versions = observation_versions.setdefault(base_key, set())
            if versions and observed_value not in versions:
                missing.append("source_revised")
            versions.add(observed_value)
            observation_key = tuple(item[field].strip() for field in
                                   ("metric_id", "scope", "period", "source_ref", "observed_at"))
            if observation_key in observation_keys:
                missing.append("duplicate_observation")
            observation_keys.add(observation_key)
    if len(scopes) > 1:
        missing.append("incompatible_scope")
    if require_compatible_period and len(periods) > 1:
        missing.append("incompatible_period")
    if len(metric_ids) > 1:
        missing.append("incompatible_metric")
    if len(currencies) > 1:
        missing.append("incompatible_currency")
    if currencies and missing_currency:
        missing.append("incompatible_currency")
    if any(status in {"missing", "not_calculable"} for status in statuses):
        missing.append("incomplete_observation")
    if any(item.get("value") is None and item.get("status", "missing") not in {"missing", "not_calculable"}
           for item in observations):
        missing.append("incomplete_observation")
    if any(status == "estimated" for status in statuses):
        missing.append("estimated_observation")
    if any(status in {"stale", "partial"} for status in statuses):
        missing.append("source_not_current")
    return {"status": "ready" if not missing else "inconclusive", "missing_data": list(dict.fromkeys(missing)),
            "metric_ids": sorted(metric_ids), "scopes": sorted(scopes), "periods": sorted(periods),
            "source_refs": sorted(source_refs), "observed_at": sorted(observed_at),
            "currencies": sorted(currencies), "statuses": list(statuses),
            "status_counts": {status: statuses.count(status) for status in sorted(set(statuses))},
            "observation_count": len(observations),
            "evidence_refs": list(dict.fromkeys(refs)),
            "coverage": "complete" if not missing else "partial", "causal_claim": False}


def establish_baseline(*, baseline_ref: str, period: Mapping[str, Any], metric_refs: list[str],
                       history_available: bool, event_refs: list[str] | None = None,
                       evidence_refs: list[str] | None = None) -> dict[str, Any]:
    """Fix the historical slice and method before interpreting changes."""
    baseline_ref = _text(baseline_ref, "baseline_ref_required")
    if not isinstance(period, Mapping):
        raise AnalysisQualityError("baseline_period_required")
    normalized_period: dict[str, str] = {}
    for field in ("from", "to", "timezone"):
        try:
            normalized_period[field] = _text(period.get(field), "baseline_period_required")
        except AnalysisQualityError:
            raise AnalysisQualityError("baseline_period_required") from None
    start = _period_boundary(normalized_period["from"])
    end = _period_boundary(normalized_period["to"])
    if end < start:
        raise AnalysisQualityError("baseline_period_invalid")
    if not isinstance(history_available, bool):
        raise AnalysisQualityError("history_available_invalid")
    refs = _refs(metric_refs)
    if not refs:
        raise AnalysisQualityError("baseline_metrics_required")
    normalized_event_refs = _refs(event_refs, "event_refs_invalid")
    normalized_evidence_refs = _refs(evidence_refs, "evidence_refs_invalid")
    missing = [] if history_available else ["historical_period"]
    return {"status": "ready" if not missing else "inconclusive", "baseline_ref": baseline_ref,
            "period": normalized_period,
            "metric_refs": refs, "event_refs": normalized_event_refs, "evidence_refs": normalized_evidence_refs,
            "missing_data": missing,
            "method": "fixed_historical_slice", "causal_claim": False}


def evaluate_change(*, baseline: Mapping[str, Any], current: Mapping[str, Any], metric_ref: str,
                    confounders: list[str], evidence_refs: list[str], direction: str | None = None) -> dict[str, Any]:
    """Compare observed values while refusing exclusive attribution to one change."""
    if not isinstance(baseline, Mapping) or not isinstance(current, Mapping):
        raise AnalysisQualityError("change_values_required")
    metric_ref = _text(metric_ref, "metric_ref_required")
    if not isinstance(confounders, list) or any(not isinstance(item, str) or not item.strip() for item in confounders):
        raise AnalysisQualityError("confounders_invalid")
    confounders = list(dict.fromkeys(item.strip() for item in confounders))
    if direction is not None:
        if not isinstance(direction, str):
            raise AnalysisQualityError("direction_invalid")
        direction = direction.strip()
        if direction not in {"up", "down", "flat"}:
            raise AnalysisQualityError("direction_invalid")
    refs = _refs(evidence_refs, "evidence_refs_invalid")
    for item in (baseline, current):
        refs.extend(_refs(item.get("evidence_refs"), "evidence_refs_invalid"))
    refs = list(dict.fromkeys(refs))
    raw_metric_ids = [item.get("metric_id").strip() if isinstance(item.get("metric_id"), str) else item.get("metric_id")
                      for item in (baseline, current) if item.get("metric_id") is not None]
    if any(not isinstance(metric_id, str) or not metric_id.strip() for metric_id in raw_metric_ids):
        raise AnalysisQualityError("metric_identity_invalid")
    observed_metric_ids = set(raw_metric_ids)
    if len(observed_metric_ids) > 1 or any(metric_id != metric_ref for metric_id in observed_metric_ids):
        return {"classification": "inconclusive", "reason": "incompatible_metric", "metric_ref": metric_ref,
                "observed_metric_ids": sorted(observed_metric_ids), "evidence_refs": refs,
                "causal_claim": False, "next_action": "align metric identity before comparing"}
    for item in (baseline, current):
        value = item.get("value")
        if value is None:
            continue
        if isinstance(value, bool):
            raise AnalysisQualityError("change_value_invalid")
        try:
            finite = math.isfinite(value)
        except (TypeError, ValueError, OverflowError):
            raise AnalysisQualityError("change_value_invalid") from None
        if not finite:
            raise AnalysisQualityError("change_value_invalid")
    baseline_currency = _optional_currency(baseline.get("currency"))
    current_currency = _optional_currency(current.get("currency"))
    if baseline_currency != current_currency:
        return {"classification": "inconclusive", "reason": "incompatible_currency", "metric_ref": metric_ref,
                "evidence_refs": refs, "causal_claim": False, "next_action": "align currency or define FX"}
    baseline_scope = _optional_scope(baseline.get("scope"))
    current_scope = _optional_scope(current.get("scope"))
    if baseline_scope is None or current_scope is None:
        return {"classification": "inconclusive", "reason": "missing_scope", "metric_ref": metric_ref,
                "evidence_refs": refs, "causal_claim": False, "next_action": "provide compatible analysis scope"}
    if baseline_scope != current_scope:
        return {"classification": "inconclusive", "reason": "incompatible_scope", "metric_ref": metric_ref,
                "evidence_refs": refs, "causal_claim": False, "next_action": "align analysis scope"}
    allowed_statuses = {"available", "missing", "stale", "partial", "estimated", "not_calculable"}
    statuses: list[str] = []
    for item in (baseline, current):
        status = item.get("status")
        if status is not None:
            if not isinstance(status, str):
                raise AnalysisQualityError("observation_status_invalid")
            status = status.strip()
            if status not in allowed_statuses:
                raise AnalysisQualityError("observation_status_invalid")
            statuses.append(status)
    if any(status in {"missing", "not_calculable"} for status in statuses):
        return {"classification": "inconclusive", "reason": "incomplete_observation", "metric_ref": metric_ref,
                "evidence_refs": refs, "causal_claim": False, "next_action": "collect complete observations"}
    if any(status in {"stale", "partial"} for status in statuses):
        return {"classification": "inconclusive", "reason": "source_not_current", "metric_ref": metric_ref,
                "evidence_refs": refs, "causal_claim": False, "next_action": "refresh compatible observations"}
    if any(status == "estimated" for status in statuses):
        return {"classification": "inconclusive", "reason": "estimated_observation", "metric_ref": metric_ref,
                "evidence_refs": refs, "causal_claim": False, "next_action": "replace estimates with observed data"}
    if baseline.get("value") is None or current.get("value") is None:
        return {"classification": "inconclusive", "reason": "missing_value", "metric_ref": metric_ref,
                "evidence_refs": refs, "causal_claim": False, "next_action": "collect compatible observations"}
    try:
        delta = current["value"] - baseline["value"]
    except TypeError:
        raise AnalysisQualityError("change_value_invalid") from None
    if confounders:
        return {"classification": "inconclusive", "reason": "confounders_present", "metric_ref": metric_ref,
                "delta": delta, "confounders": list(confounders), "evidence_refs": refs,
                "causal_claim": False, "next_action": "separate interventions or run controlled test"}
    observed_direction = "up" if delta > 0 else "down" if delta < 0 else "flat"
    if direction is not None and direction != observed_direction:
        return {"classification": "inconclusive", "reason": "direction_mismatch", "metric_ref": metric_ref,
                "delta": delta, "observed_direction": observed_direction, "expected_direction": direction,
                "evidence_refs": refs, "causal_claim": False,
                "next_action": "reconcile expected direction with observed values"}
    return {"classification": "supported", "reason": "observed_change", "metric_ref": metric_ref,
            "delta": delta, "observed_direction": observed_direction, "evidence_refs": refs,
            "causal_claim": False, "next_action": "review alongside intervention history"}


__all__ = ["AnalysisQualityError", "assess_series_quality", "establish_baseline", "evaluate_change"]
