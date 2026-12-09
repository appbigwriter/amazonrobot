"""Deterministic, review-only Ads stop-rule evaluation."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any


class StopRuleError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def evaluate_stop_rules(rules: list[str], *, metrics: Mapping[str, Any], observed_spend: Any = None) -> dict[str, Any]:
    if not isinstance(rules, list) or not rules or any(not isinstance(item, str) or not item.strip() for item in rules):
        raise StopRuleError("stop_rules_required")
    if not isinstance(metrics, Mapping):
        raise StopRuleError("stop_metrics_required")
    values = dict(metrics)
    if observed_spend is not None:
        values.setdefault("spend", observed_spend)
    triggered: list[str] = []
    missing: list[str] = []
    normalized = list(dict.fromkeys(item.strip() for item in rules))
    for rule in normalized:
        key, separator, threshold_text = rule.rpartition("_")
        if not separator or key not in {"acos_gt", "roas_lt", "spend_gt", "stock_below"}:
            missing.append("stop_rule:" + rule)
            continue
        try:
            threshold = Decimal(threshold_text)
        except (InvalidOperation, TypeError, ValueError):
            raise StopRuleError("stop_rule_invalid") from None
        if not threshold.is_finite() or threshold < 0:
            raise StopRuleError("stop_rule_invalid")
        metric_name = {"acos_gt": "acos", "roas_lt": "roas", "spend_gt": "spend", "stock_below": "stock"}[key]
        if metric_name not in values or values[metric_name] is None:
            missing.append("metric:" + metric_name)
            continue
        try:
            value = Decimal(str(values[metric_name]))
        except (InvalidOperation, TypeError, ValueError):
            raise StopRuleError("stop_metric_invalid") from None
        if not value.is_finite() or value < 0:
            raise StopRuleError("stop_metric_invalid")
        if (key == "acos_gt" and value > threshold) or (key == "roas_lt" and value < threshold) or (key == "spend_gt" and value > threshold) or (key == "stock_below" and value < threshold):
            triggered.append(rule)
    status = "triggered" if triggered else "unknown" if missing else "clear"
    return {"status": status, "rules": normalized, "triggered": triggered,
            "missing_data": list(dict.fromkeys(missing)), "external_mutation": "not_executed"}


__all__ = ["StopRuleError", "evaluate_stop_rules"]
