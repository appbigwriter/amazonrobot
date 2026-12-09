"""Quality-aware, deterministic derived metrics (SPEC-05).

The module keeps an observed zero distinct from missing data and refuses to
aggregate incompatible scopes or currencies.  It performs no causal inference.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any


QUALITY_STATUSES = frozenset({"available", "missing", "stale", "partial", "estimated", "not_calculable"})
_FORMULAS = {
    "acos": ("spend / attributed_sales * 100", Decimal("100")),
    "roas": ("attributed_sales / spend", Decimal("1")),
    "ctr": ("clicks / impressions * 100", Decimal("100")),
    "cpc": ("spend / clicks", Decimal("1")),
    "conversion_rate": ("orders / sessions * 100", Decimal("100")),
    "tacos": ("spend / total_sales * 100", Decimal("100")),
}


class MetricQualityError(ValueError):
    """Stable validation error for local metric contracts."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _decimal(value: Any, code: str) -> Decimal:
    if isinstance(value, bool):
        raise MetricQualityError(code)
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise MetricQualityError(code) from None
    if not number.is_finite():
        raise MetricQualityError(code)
    return number


@dataclass(frozen=True)
class MetricObservation:
    metric_id: str
    value: Decimal | int | float | None
    status: str
    scope: str
    period: str
    currency: str | None = None
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.metric_id, str) or not self.metric_id.strip():
            raise MetricQualityError("metric_id_required")
        metric_id = self.metric_id.strip()
        status = self.status.strip() if isinstance(self.status, str) else self.status
        if not isinstance(status, str) or status not in QUALITY_STATUSES:
            raise MetricQualityError("metric_status_invalid")
        if not isinstance(self.scope, str) or not self.scope.strip():
            raise MetricQualityError("metric_scope_required")
        scope = self.scope.strip()
        if not isinstance(self.period, str) or not self.period.strip():
            raise MetricQualityError("metric_period_required")
        period = self.period.strip()
        currency = self.currency.strip() if isinstance(self.currency, str) else self.currency
        if currency is not None and (not isinstance(currency, str) or len(currency) != 3 or not currency.isupper()):
            raise MetricQualityError("metric_currency_invalid")
        if not isinstance(self.evidence_ids, (tuple, list)):
            raise MetricQualityError("metric_evidence_invalid")
        evidence_ids: list[str] = []
        for ref in self.evidence_ids:
            if not isinstance(ref, str) or not ref.strip():
                raise MetricQualityError("metric_evidence_invalid")
            clean = ref.strip()
            if clean not in evidence_ids:
                evidence_ids.append(clean)
        parsed = None if self.value is None else _decimal(self.value, "metric_value_invalid")
        if self.status in {"available", "estimated"} and parsed is None:
            raise MetricQualityError("metric_value_required")
        object.__setattr__(self, "metric_id", metric_id)
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "scope", scope)
        object.__setattr__(self, "period", period)
        object.__setattr__(self, "currency", currency)
        object.__setattr__(self, "evidence_ids", tuple(evidence_ids))
        object.__setattr__(self, "value", parsed)


@dataclass(frozen=True)
class DerivedMetric:
    metric_id: str
    value: Decimal | None
    status: str
    formula: str
    inputs: dict[str, object]
    evidence_ids: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def derive_metric(metric_id: str, numerator: MetricObservation,
                  denominator: MetricObservation) -> DerivedMetric:
    """Derive a ratio while preserving quality, scope and evidence metadata."""
    if not isinstance(metric_id, str) or not metric_id.strip():
        raise MetricQualityError("derived_metric_id_required")
    if not isinstance(numerator, MetricObservation) or not isinstance(denominator, MetricObservation):
        raise MetricQualityError("metric_observations_invalid")
    key = metric_id.strip().lower()
    formula, scale = _FORMULAS.get(key, (f"{key}=numerator / denominator", Decimal("1")))
    evidence = tuple(dict.fromkeys((*numerator.evidence_ids, *denominator.evidence_ids)))
    inputs = {
        "numerator": numerator.value, "denominator": denominator.value,
        "numerator_period": numerator.period, "denominator_period": denominator.period,
    }
    if numerator.scope != denominator.scope:
        return DerivedMetric(key, None, "blocked", formula, inputs, evidence, ("incompatible_scope",))
    if numerator.period != denominator.period:
        return DerivedMetric(key, None, "blocked", formula, inputs, evidence, ("incompatible_period",))
    if numerator.currency != denominator.currency:
        return DerivedMetric(key, None, "blocked", formula, inputs, evidence, ("incompatible_currency",))
    if numerator.value is None:
        return DerivedMetric(key, None, "missing", formula, inputs, evidence, ("missing_numerator",))
    if denominator.value is None:
        return DerivedMetric(key, None, "missing", formula, inputs, evidence, ("missing_denominator",))
    if numerator.status in {"missing", "not_calculable"}:
        return DerivedMetric(key, None, "missing", formula, inputs, evidence, ("numerator_unavailable",))
    if denominator.status in {"missing", "not_calculable"}:
        return DerivedMetric(key, None, "missing", formula, inputs, evidence, ("denominator_unavailable",))
    if numerator.status in {"stale", "partial"} or denominator.status in {"stale", "partial"}:
        return DerivedMetric(key, None, "partial", formula, inputs, evidence, ("source_not_current",))
    if denominator.value == 0:
        return DerivedMetric(key, None, "not_calculable", formula, inputs, evidence, ("missing_denominator",))
    status = "estimated" if "estimated" in {numerator.status, denominator.status} else "available"
    return DerivedMetric(key, numerator.value / denominator.value * scale, status,
                         formula, inputs, evidence,
                         ("estimated_input",) if status == "estimated" else ())


def compare_metric(current: MetricObservation, previous: MetricObservation) -> DerivedMetric:
    """Compare same metric across compatible periods without implying causality."""
    if not isinstance(current, MetricObservation) or not isinstance(previous, MetricObservation):
        raise MetricQualityError("metric_observations_invalid")
    formula = "current - previous"
    evidence = tuple(dict.fromkeys((*current.evidence_ids, *previous.evidence_ids)))
    inputs = {
        "current": current.value, "previous": previous.value,
        "current_period": current.period, "previous_period": previous.period,
    }
    if current.metric_id != previous.metric_id:
        return DerivedMetric(current.metric_id, None, "blocked", formula, inputs, evidence, ("incompatible_metric",))
    if current.scope != previous.scope:
        return DerivedMetric(current.metric_id, None, "blocked", formula, inputs, evidence, ("incompatible_scope",))
    if current.currency != previous.currency:
        return DerivedMetric(current.metric_id, None, "blocked", formula, inputs, evidence, ("incompatible_currency",))
    if current.value is None or previous.value is None:
        return DerivedMetric(current.metric_id, None, "missing", formula, inputs, evidence, ("incomplete_period",))
    if current.status in {"missing", "not_calculable"} or previous.status in {"missing", "not_calculable"}:
        return DerivedMetric(current.metric_id, None, "missing", formula, inputs, evidence, ("incomplete_period",))
    if current.status in {"stale", "partial"} or previous.status in {"stale", "partial"}:
        return DerivedMetric(current.metric_id, None, "partial", formula, inputs, evidence, ("source_not_current",))
    status = "estimated" if "estimated" in {current.status, previous.status} else "available"
    return DerivedMetric(current.metric_id, current.value - previous.value, status, formula, inputs, evidence,
                         ("estimated_input",) if status == "estimated" else ())


__all__ = [
    "DerivedMetric", "MetricObservation", "MetricQualityError", "QUALITY_STATUSES",
    "compare_metric", "derive_metric",
]
