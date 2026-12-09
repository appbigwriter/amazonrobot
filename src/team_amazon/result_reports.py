"""Context-bound comparison reports with explicit coverage limits (SPEC-21)."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any

from .analysis_quality import AnalysisQualityError, assess_series_quality, evaluate_change


class ResultReportError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ResultReportError(code)
    return value.strip()


def build_comparison_report(*, report_id: str, context: Mapping[str, Any], period: Mapping[str, Any],
                            baseline: Mapping[str, Any], current: Mapping[str, Any], metric_ref: str,
                            confounders: list[str], evidence_refs: list[str]) -> dict[str, Any]:
    """Generate a comparison snapshot; incompatible blocks never get summed."""
    report_id = _text(report_id, "report_id_required")
    if not isinstance(context, Mapping) or not context:
        raise ResultReportError("report_context_required")
    normalized_context = dict(context)
    for key in ("account_id", "marketplace_id"):
        if key in normalized_context:
            if not isinstance(normalized_context[key], str) or not normalized_context[key].strip():
                raise ResultReportError("report_context_invalid")
            normalized_context[key] = normalized_context[key].strip()
    if "product_ids" in normalized_context:
        product_ids = normalized_context["product_ids"]
        if (not isinstance(product_ids, (list, tuple))
                or any(not isinstance(product_id, str) or not product_id.strip() for product_id in product_ids)):
            raise ResultReportError("report_context_invalid")
        normalized_context["product_ids"] = list(dict.fromkeys(product_id.strip() for product_id in product_ids))
    if not isinstance(period, Mapping):
        raise ResultReportError("report_period_required")
    if (not isinstance(period.get("from"), str) or not period["from"].strip()
            or not isinstance(period.get("to"), str) or not period["to"].strip()):
        raise ResultReportError("report_period_required")
    normalized_period = {"from": period["from"].strip(), "to": period["to"].strip()}
    if "timezone" in period:
        if not isinstance(period["timezone"], str) or not period["timezone"].strip():
            raise ResultReportError("report_period_required")
        normalized_period["timezone"] = period["timezone"].strip()
    if not isinstance(baseline, Mapping) or not isinstance(current, Mapping):
        raise ResultReportError("report_observations_required")
    metric_ref = _text(metric_ref, "report_metric_required")
    if not isinstance(confounders, list) or any(not isinstance(item, str) or not item.strip() for item in confounders):
        raise ResultReportError("report_confounders_invalid")
    confounders = list(dict.fromkeys(item.strip() for item in confounders))
    if not isinstance(evidence_refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
        raise ResultReportError("report_evidence_invalid")
    evidence_refs = list(dict.fromkeys(ref.strip() for ref in evidence_refs))
    observations = [baseline, current]
    try:
        # Baseline/current are intentionally different windows; all other
        # quality checks still apply and same-period aggregates remain strict.
        quality = assess_series_quality(observations, require_compatible_period=False)
    except AnalysisQualityError as exc:
        raise ResultReportError(exc.code) from None
    if not evidence_refs and not quality["evidence_refs"]:
        quality = {
            **quality,
            "status": "inconclusive",
            "coverage": "partial",
            "missing_data": list(dict.fromkeys([*quality["missing_data"], "evidence_refs"])),
        }
    comparison: dict[str, Any]
    if quality["status"] != "ready":
        comparison = {"classification": "inconclusive", "reason": "incompatible_or_incomplete_series",
                      "missing_data": list(quality["missing_data"]), "causal_claim": False}
    else:
        try:
            comparison = evaluate_change(baseline=baseline, current=current, metric_ref=metric_ref,
                                         confounders=confounders, evidence_refs=evidence_refs)
        except AnalysisQualityError as exc:
            raise ResultReportError(exc.code) from None
    refs = list(dict.fromkeys([*quality["evidence_refs"], *evidence_refs]))
    return {"status": "ready" if comparison.get("classification") == "supported" else "inconclusive",
            "report_id": report_id, "context": deepcopy(normalized_context), "period": dict(normalized_period),
            "metric_ref": metric_ref, "quality": quality, "comparison": comparison,
            "classification": comparison.get("classification"), "reason": comparison.get("reason"),
            "next_action": comparison.get("next_action"), "delta": comparison.get("delta"),
            "confounders": list(confounders),
            "evidence_refs": refs, "coverage": quality["coverage"],
            "observation_periods": list(quality["periods"]),
            "source_refs": list(quality["source_refs"]), "observed_at": list(quality["observed_at"]),
            "statuses": list(quality["statuses"]), "status_counts": dict(quality["status_counts"]),
            "observation_count": quality["observation_count"],
            "missing_data": list(quality["missing_data"]),
            "limitations": ["observed_difference_is_not_causal", *quality["missing_data"]],
            "causal_claim": False, "export_scope": deepcopy(normalized_context), "external_mutation": "not_executed"}


__all__ = ["ResultReportError", "build_comparison_report"]
