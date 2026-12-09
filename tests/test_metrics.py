from decimal import Decimal

import pytest

from team_amazon.metrics import MetricDefinition, MetricDictionary, MetricResult, MetricSeries, calculate, calculate_margin, compare


def test_calculate_rejects_non_finite_and_boolean_values():
    for value in (True, float("nan"), float("inf"), "not-a-number"):
        with pytest.raises(ValueError, match="metric_value_invalid"):
            calculate("sessions", value, 10)
    with pytest.raises(ValueError, match="metric_name_invalid"):
        calculate(" ", 1, 2)
    with pytest.raises(ValueError, match="metric_context_invalid"):
        calculate("sessions", 1, 2, scope={"account": "a"})
    with pytest.raises(ValueError, match="metric_context_invalid"):
        calculate("sessions", 1, 2, source=None)


def test_calculate_preserves_normalized_context_when_input_is_missing():
    result = calculate("sessions", None, 2, scope=" account ", source=" report ")
    assert result.inputs == {"numerator": None, "denominator": Decimal("2"), "scope": "account", "source": "report"}
    with pytest.raises(ValueError, match="metric_value_invalid"):
        calculate("sessions", None, float("nan"))


def test_calculate_preserves_context_when_denominator_is_zero():
    result = calculate("acos", 10, 0, scope=" account ", source=" report ")
    assert result.status == "not_calculable"
    assert result.inputs["scope"] == "account" and result.inputs["source"] == "report"


def test_series_rejects_non_finite_values_without_mutating_state():
    series = MetricSeries()
    series.put("2026-01", 2)
    with pytest.raises(ValueError, match="metric_value_invalid"):
        series.put("2026-02", float("nan"))
    assert series.values == {"2026-01": Decimal("2")}
    with pytest.raises(ValueError, match="metric_period_invalid"):
        series.put("", 3)
    with pytest.raises(ValueError, match="metric_period_invalid"):
        series.put(None, 3)
    series.put(" 2026-02 ", 4)
    assert series.values["2026-02"] == Decimal("4")


def test_series_average_revalidates_public_values():
    series = MetricSeries(values={"2026-01": "2", "2026-02": None})
    assert series.average() == Decimal("2")
    series.values["2026-03"] = float("nan")
    with pytest.raises(ValueError, match="metric_value_invalid"):
        series.average()
    series.values.pop("2026-03")
    series.values[""] = Decimal("2")
    with pytest.raises(ValueError, match="metric_period_invalid"):
        series.average()
    series.values.pop("")
    series.values[" 2026-01 "] = Decimal("2")
    with pytest.raises(ValueError, match="metric_period_conflict"):
        series.average()
    broken = MetricSeries()
    broken.values = []
    with pytest.raises(ValueError, match="metric_series_invalid"):
        broken.average()
    with pytest.raises(ValueError, match="metric_series_invalid"):
        broken.put("2026-01", 1)


def test_compare_blocks_different_metric_names():
    current = MetricResult("orders", Decimal("3"), "calculated", "x", {})
    previous = MetricResult("sessions", Decimal("10"), "calculated", "x", {})
    result = compare(current, previous, "BRL", "BRL")
    assert result.status == "blocked" and result.caveats == ("incompatible_metric",)
    with pytest.raises(ValueError, match="currency_invalid"):
        compare(current, current, "BRL", {"code": "BRL"})
    with pytest.raises(ValueError, match="metric_name_invalid"):
        compare(MetricResult("", Decimal("1"), "calculated", "x", {}), current, "BRL", "BRL")


def test_margin_rejects_invalid_costs_but_keeps_missing_cost_estimate():
    with pytest.raises(ValueError, match="metric_value_invalid"):
        calculate_margin(100, {"cost": float("inf")})
    with pytest.raises(ValueError, match="costs_invalid"):
        calculate_margin(100, [("cost", 20)])
    estimated = calculate_margin(100, {"cost": 20}, required_costs=("cost", "shipping"))
    assert estimated.status == "estimated" and estimated.value == Decimal("80")
    with pytest.raises(ValueError, match="cost_name_invalid"):
        calculate_margin(100, {1: 20})
    with pytest.raises(ValueError, match="required_costs_invalid"):
        calculate_margin(100, {"cost": 20}, required_costs=("",))
    with pytest.raises(ValueError, match="metric_value_invalid"):
        calculate_margin(-1, {"cost": 20})
    with pytest.raises(ValueError, match="metric_value_invalid"):
        calculate_margin(100, {"cost": -1})
    normalized = calculate_margin(100, {" cost ": 20}, required_costs=("cost",))
    assert normalized.status == "calculated" and normalized.inputs["costs"] == {"cost": Decimal("20")}
    with pytest.raises(ValueError, match="cost_name_conflict"):
        calculate_margin(100, {"cost": 20, " cost ": 30})
    unavailable = calculate_margin(None, {" cost ": 20}, required_costs=("cost", "shipping"))
    assert unavailable.status == "unavailable"
    assert unavailable.inputs == {"revenue": None, "costs": {"cost": Decimal("20")},
                                  "missing": ("shipping",), "required_costs": ("cost", "shipping")}
    with pytest.raises(ValueError, match="metric_value_invalid"):
        calculate_margin(None, {"cost": -1})


def test_metric_dictionary_rejects_invalid_or_conflicting_definitions():
    dictionary = MetricDictionary()
    definition = MetricDefinition("orders_per_click", "orders", "clicks", "same_period", "report")
    assert dictionary.register(definition) is definition
    assert dictionary.register(definition) is definition
    with pytest.raises(ValueError, match="metric_definition_conflict"):
        dictionary.register(MetricDefinition("orders_per_click", "orders", "sessions", "same_period", "report"))
    with pytest.raises(ValueError, match="metric_definition_invalid"):
        dictionary.register(MetricDefinition("", "orders", "clicks", "same_period", "report"))


def test_metric_dictionary_normalizes_keys_and_validates_compatibility():
    dictionary = MetricDictionary()
    definition = MetricDefinition(" orders_per_click ", " orders ", "clicks", "same_period", " report ")
    assert dictionary.register(definition) is definition
    assert dictionary.require_compatible("orders_per_click", numerator="orders", denominator=" clicks ", scope="same_period") is definition
    with pytest.raises(ValueError, match="metric_definition_conflict"):
        dictionary.register(MetricDefinition("orders_per_click", "orders", "sessions", "same_period", "report"))
    with pytest.raises(ValueError, match="incompatible_metric_definition"):
        dictionary.require_compatible("orders_per_click", numerator="orders", denominator="sessions", scope="same_period")
    with pytest.raises(ValueError, match="metric_definition_invalid"):
        dictionary.require_compatible([], numerator="orders", denominator="clicks", scope="same_period")
    dictionary.definitions["broken"] = {"name": "broken"}
    with pytest.raises(ValueError, match="metric_definition_invalid"):
        dictionary.require_compatible("broken", numerator="orders", denominator="clicks", scope="same_period")
    dictionary.definitions = []
    with pytest.raises(ValueError, match="metric_dictionary_invalid"):
        dictionary.register(MetricDefinition("orders", "orders", "clicks", "same_period", "report"))
    with pytest.raises(ValueError, match="metric_dictionary_invalid"):
        dictionary.require_compatible("orders", numerator="orders", denominator="clicks", scope="same_period")


def test_compare_rejects_invalid_result_shapes_and_values():
    with pytest.raises(ValueError, match="metric_results_invalid"):
        compare({"name": "sales"}, MetricResult("sales", 1, "calculated", "x", {}), "BRL", "BRL")
    with pytest.raises(ValueError, match="metric_value_invalid"):
        compare(MetricResult("sales", float("nan"), "calculated", "x", {}),
                MetricResult("sales", 1, "calculated", "x", {}), "BRL", "BRL")
    with pytest.raises(ValueError, match="metric_value_invalid"):
        compare(MetricResult("sales", float("inf"), "calculated", "x", {}),
                MetricResult("orders", 1, "calculated", "x", {}), "USD", "BRL")


def test_compare_normalizes_manual_result_names():
    result = compare(MetricResult(" sales ", 12, "calculated", "x", {}),
                      MetricResult("sales", 10, "calculated", "x", {}), "BRL", "BRL")
    assert result.name == "sales" and result.value == Decimal("2")


def test_compare_preserves_unavailable_and_estimated_quality():
    unavailable = compare(MetricResult("sales", 12, "not_calculable", "x", {}),
                           MetricResult("sales", 10, "calculated", "x", {}), "BRL", "BRL")
    assert unavailable.status == "unavailable"
    estimated = compare(MetricResult("sales", 12, "estimated", "x", {}),
                        MetricResult("sales", 10, "calculated", "x", {}), "BRL", "BRL")
    assert estimated.status == "estimated" and estimated.caveats == ("estimated_input",)


def test_compare_rejects_non_text_quality_status():
    with pytest.raises(ValueError, match="metric_status_invalid"):
        compare(MetricResult("sales", 12, [], "x", {}),
                MetricResult("sales", 10, "calculated", "x", {}), "BRL", "BRL")
    with pytest.raises(ValueError, match="metric_inputs_invalid"):
        compare(MetricResult("sales", 12, "calculated", "x", []),
                MetricResult("sales", 10, "calculated", "x", {}), "BRL", "BRL")


def test_compare_blocks_explicit_scope_mismatch_and_preserves_context():
    result = compare(
        MetricResult("sales", 12, "calculated", "x", {"scope": "account/a"}),
        MetricResult("sales", 10, "calculated", "x", {"scope": "account/b"}),
        "BRL", "BRL",
    )
    assert result.status == "blocked"
    assert result.caveats == ("incompatible_scope",)
    assert result.inputs["current_scope"] == "account/a"
    assert result.inputs["current_currency"] == "BRL"
    assert result.inputs["previous_currency"] == "BRL"


def test_compare_preserves_source_provenance_without_blocking_source_change():
    result = compare(
        MetricResult("sales", 12, "calculated", "x", {"scope": "a", "source": "new-report"}),
        MetricResult("sales", 10, "calculated", "x", {"scope": "a", "source": "old-report"}),
        "BRL", "BRL",
    )
    assert result.value == Decimal("2")
    assert result.inputs["current_source"] == "new-report"
    assert result.inputs["previous_source"] == "old-report"
    normalized = compare(
        MetricResult("sales", 12, "calculated", "x", {"scope": " a ", "source": " new-report "}),
        MetricResult("sales", 10, "calculated", "x", {"scope": "a", "source": "old-report"}),
        "BRL", "BRL",
    )
    assert normalized.value == Decimal("2")
