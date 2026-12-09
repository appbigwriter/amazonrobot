"""Métricas rastreáveis, sem transformar ausência em zero (SPEC-05)."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from dataclasses import field
import math


def _finite_decimal(value: object, code: str = "metric_value_invalid") -> Decimal:
    if isinstance(value, bool):
        raise ValueError(code)
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(code) from None
    if not number.is_finite():
        raise ValueError(code)
    try:
        math.isfinite(number)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(code) from None
    return number


@dataclass(frozen=True)
class MetricDefinition:
    name: str
    numerator: str
    denominator: str
    scope: str
    source: str


class MetricDictionary:
    """Registry that prevents semantically incompatible denominators."""

    def __init__(self) -> None:
        self.definitions: dict[str, MetricDefinition] = {}

    def register(self, definition: MetricDefinition) -> MetricDefinition:
        if not isinstance(self.definitions, dict):
            raise ValueError("metric_dictionary_invalid")
        if not isinstance(definition, MetricDefinition):
            raise ValueError("metric_definition_invalid")
        fields = (definition.name, definition.numerator, definition.denominator,
                  definition.scope, definition.source)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("metric_definition_invalid")
        normalized = tuple(value.strip() for value in fields)
        key = normalized[0]
        existing = self.definitions.get(key)
        if existing is not None:
            existing_fields = tuple(getattr(existing, field).strip() for field in
                                    ("name", "numerator", "denominator", "scope", "source"))
            if existing_fields != normalized:
                raise ValueError("metric_definition_conflict")
        self.definitions[key] = definition
        return definition

    def require_compatible(self, name: str, *, numerator: str, denominator: str, scope: str) -> MetricDefinition:
        if not isinstance(self.definitions, dict):
            raise ValueError("metric_dictionary_invalid")
        fields = (name, numerator, denominator, scope)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("metric_definition_invalid")
        definition = self.definitions.get(name.strip())
        if definition is not None and not isinstance(definition, MetricDefinition):
            raise ValueError("metric_definition_invalid")
        normalized = tuple(value.strip() for value in fields)
        if not definition or (definition.numerator.strip(), definition.denominator.strip(), definition.scope.strip()) != normalized[1:]:
            raise ValueError("incompatible_metric_definition")
        return definition


@dataclass(frozen=True)
class MetricResult:
    name: str
    value: Decimal | None
    status: str
    formula: str
    inputs: dict[str, object]
    caveats: tuple[str, ...] = ()


@dataclass
class MetricSeries:
    """Série que preserva ausência como ausência, nunca como zero."""

    values: dict[str, Decimal | None] = field(default_factory=dict)

    def put(self, period: str, value: Decimal | int | float | None) -> None:
        if not isinstance(self.values, dict):
            raise ValueError("metric_series_invalid")
        if not isinstance(period, str) or not period.strip():
            raise ValueError("metric_period_invalid")
        period = period.strip()
        self.values[period] = None if value is None else _finite_decimal(value)

    def average(self) -> Decimal | None:
        if not isinstance(self.values, dict):
            raise ValueError("metric_series_invalid")
        available: list[Decimal] = []
        normalized_periods: set[str] = set()
        for period, value in self.values.items():
            if not isinstance(period, str) or not period.strip():
                raise ValueError("metric_period_invalid")
            normalized_period = period.strip()
            if normalized_period in normalized_periods:
                raise ValueError("metric_period_conflict")
            normalized_periods.add(normalized_period)
            if value is not None:
                available.append(_finite_decimal(value))
        return sum(available, Decimal(0)) / len(available) if available else None


def calculate(name: str, numerator: Decimal | int | float | None, denominator: Decimal | int | float | None, *, scope: str = "", source: str = "") -> MetricResult:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("metric_name_invalid")
    if not isinstance(scope, str) or not isinstance(source, str):
        raise ValueError("metric_context_invalid")
    name = name.strip()
    scope = scope.strip()
    source = source.strip()
    if numerator is None or denominator is None:
        normalized_numerator = None if numerator is None else _finite_decimal(numerator)
        normalized_denominator = None if denominator is None else _finite_decimal(denominator)
        return MetricResult(name, None, "unavailable", f"{name}=numerator/denominator",
                            {"numerator": normalized_numerator, "denominator": normalized_denominator,
                             "scope": scope, "source": source},
                            ("missing_input",))
    n, d = _finite_decimal(numerator), _finite_decimal(denominator)
    if d == 0:
        return MetricResult(name, None, "not_calculable", f"{name}=numerator/denominator",
                            {"numerator": n, "denominator": d, "scope": scope, "source": source},
                            ("division_by_zero",))
    return MetricResult(name, n / d, "calculated", f"{name}={n}/{d}", {"numerator": n, "denominator": d, "scope": scope, "source": source})


def compare(current: MetricResult, previous: MetricResult, currency: str, previous_currency: str) -> MetricResult:
    if not isinstance(current, MetricResult) or not isinstance(previous, MetricResult):
        raise ValueError("metric_results_invalid")
    if not isinstance(current.inputs, dict) or not isinstance(previous.inputs, dict):
        raise ValueError("metric_inputs_invalid")
    if (not isinstance(current.name, str) or not current.name.strip()
            or not isinstance(previous.name, str) or not previous.name.strip()):
        raise ValueError("metric_name_invalid")
    current_name = current.name.strip()
    previous_name = previous.name.strip()
    if current.value is not None:
        _finite_decimal(current.value)
    if previous.value is not None:
        _finite_decimal(previous.value)
    if not isinstance(current.status, str) or not isinstance(previous.status, str):
        raise ValueError("metric_status_invalid")
    current_scope = current.inputs.get("scope")
    previous_scope = previous.inputs.get("scope")
    current_source = current.inputs.get("source")
    previous_source = previous.inputs.get("source")
    context_values = (current_scope, previous_scope, current_source, previous_source)
    if any(context_value is not None and not isinstance(context_value, str) for context_value in context_values):
        raise ValueError("metric_context_invalid")
    current_scope = current_scope.strip() if isinstance(current_scope, str) else None
    previous_scope = previous_scope.strip() if isinstance(previous_scope, str) else None
    current_source = current_source.strip() if isinstance(current_source, str) else None
    previous_source = previous_source.strip() if isinstance(previous_source, str) else None
    comparison_inputs: dict[str, object] = {
        "current": current.value, "previous": previous.value,
        "current_currency": currency, "previous_currency": previous_currency,
    }
    if current_scope or previous_scope:
        comparison_inputs["current_scope"] = current_scope
        comparison_inputs["previous_scope"] = previous_scope
    if current_source or previous_source:
        comparison_inputs["current_source"] = current_source
        comparison_inputs["previous_source"] = previous_source
    for value in (currency, previous_currency):
        if not isinstance(value, str) or len(value) != 3 or not value.isupper():
            raise ValueError("currency_invalid")
    if current_name != previous_name:
        return MetricResult(current_name, None, "blocked", "comparison", comparison_inputs, ("incompatible_metric",))
    if current_scope != previous_scope and (current_scope or previous_scope):
        return MetricResult(current_name, None, "blocked", "comparison", comparison_inputs, ("incompatible_scope",))
    if currency != previous_currency:
        return MetricResult(current_name, None, "blocked", "comparison", comparison_inputs, ("incompatible_currency",))
    if current.value is None or previous.value is None:
        return MetricResult(current_name, None, "unavailable", "comparison", comparison_inputs, ("incomplete_period",))
    if current.status in {"unavailable", "not_calculable"} or previous.status in {"unavailable", "not_calculable"}:
        return MetricResult(current_name, None, "unavailable", "comparison", comparison_inputs, ("incomplete_period",))
    status = "estimated" if current.status == "estimated" or previous.status == "estimated" else "compared"
    caveats = ("estimated_input",) if status == "estimated" else ()
    return MetricResult(current_name, current.value - previous.value, status, "current-previous", comparison_inputs, caveats)


def calculate_margin(revenue: Decimal | int | float | None, costs: dict[str, Decimal | int | float | None], *, required_costs: tuple[str, ...] = ()) -> MetricResult:
    if not isinstance(costs, dict):
        raise ValueError("costs_invalid")
    if any(not isinstance(name, str) or not name.strip() for name in costs):
        raise ValueError("cost_name_invalid")
    normalized_costs: dict[str, Decimal | int | float | None] = {}
    for name, value in costs.items():
        clean_name = name.strip()
        if clean_name in normalized_costs:
            raise ValueError("cost_name_conflict")
        normalized_costs[clean_name] = value
    if not isinstance(required_costs, tuple) or any(not isinstance(name, str) or not name.strip() for name in required_costs):
        raise ValueError("required_costs_invalid")
    required_costs = tuple(dict.fromkeys(name.strip() for name in required_costs))
    numeric_costs = {name: _finite_decimal(value) for name, value in normalized_costs.items() if value is not None}
    if any(value < 0 for value in numeric_costs.values()):
        raise ValueError("metric_value_invalid")
    missing = tuple(name for name in required_costs if normalized_costs.get(name) is None)
    if revenue is None:
        caveats = ["missing_revenue"]
        if missing:
            caveats.append("incomplete_costs")
        return MetricResult("margin", None, "unavailable", "revenue-costs",
                            {"revenue": None, "costs": numeric_costs, "missing": missing,
                             "required_costs": required_costs}, tuple(caveats))
    numeric_revenue = _finite_decimal(revenue)
    if numeric_revenue < 0:
        raise ValueError("metric_value_invalid")
    result = numeric_revenue - sum(numeric_costs.values(), Decimal(0))
    caveats = ("incomplete_costs",) if missing else ()
    return MetricResult("margin", result, "estimated" if missing else "calculated", "revenue-sum(costs)",
                        {"revenue": numeric_revenue, "costs": numeric_costs, "missing": missing,
                         "required_costs": required_costs}, caveats)

