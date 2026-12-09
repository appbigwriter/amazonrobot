from decimal import Decimal

import pytest

from team_amazon.metric_quality import (
    MetricObservation,
    MetricQualityError,
    compare_metric,
    derive_metric,
)


def obs(metric, value, *, status="available", scope="account/market", period="2026-12", currency="BRL", refs=()):
    return MetricObservation(metric, value, status, scope, period, currency, refs)


def test_acos_has_explicit_formula_and_preserves_evidence():
    result = derive_metric("acos", obs("spend", "20", refs=("spend-1",)), obs("sales", "100", refs=("sales-1",)))
    assert result.value == Decimal("20")
    assert result.status == "available"
    assert result.formula == "spend / attributed_sales * 100"
    assert result.evidence_ids == ("spend-1", "sales-1")
    assert result.inputs["numerator_period"] == "2026-12"
    assert result.inputs["denominator_period"] == "2026-12"


def test_zero_sales_is_not_calculable_and_spend_is_preserved():
    result = derive_metric("acos", obs("spend", "20"), obs("sales", "0"))
    assert result.value is None
    assert result.status == "not_calculable"
    assert result.inputs["numerator"] == Decimal("20")
    assert result.warnings == ("missing_denominator",)


def test_zero_is_observed_and_missing_is_not_zero():
    zero = derive_metric("ctr", obs("clicks", "0"), obs("impressions", "100"))
    assert zero.value == Decimal("0")
    missing = derive_metric("ctr", obs("clicks", None, status="missing"), obs("impressions", "100"))
    assert missing.value is None
    assert missing.status == "missing"


def test_stale_partial_and_estimated_quality_propagate():
    stale = derive_metric("roas", obs("sales", "100", status="stale"), obs("spend", "20"))
    assert stale.status == "partial"
    estimated = derive_metric("roas", obs("sales", "100", status="estimated"), obs("spend", "20"))
    assert estimated.status == "estimated"
    assert estimated.value == Decimal("5")


@pytest.mark.parametrize("left,right,warning", [
    (obs("spend", "20", scope="a"), obs("sales", "100", scope="b"), "incompatible_scope"),
    (obs("spend", "20", currency="USD"), obs("sales", "100", currency="BRL"), "incompatible_currency"),
])
def test_incompatible_context_blocks_aggregation(left, right, warning):
    result = derive_metric("acos", left, right)
    assert result.status == "blocked"
    assert result.warnings == (warning,)


def test_incompatible_period_blocks_derived_metric():
    result = derive_metric("acos", obs("spend", "20", period="2026-11"), obs("sales", "100", period="2026-12"))
    assert result.status == "blocked"
    assert result.warnings == ("incompatible_period",)


def test_missing_currency_does_not_mix_with_declared_currency():
    result = derive_metric("acos", obs("spend", "20", currency=None), obs("sales", "100", currency="BRL"))
    assert result.status == "blocked"
    assert result.warnings == ("incompatible_currency",)


def test_compare_requires_same_metric_scope_currency_and_current_sources():
    result = compare_metric(obs("sales", "120", refs=("new",)), obs("sales", "100", refs=("old",)))
    assert result.value == Decimal("20")
    assert result.evidence_ids == ("new", "old")
    assert result.inputs["current_period"] == "2026-12"
    assert result.inputs["previous_period"] == "2026-12"
    blocked = compare_metric(obs("sales", "120", currency="USD"), obs("sales", "100", currency="BRL"))
    assert blocked.status == "blocked"
    partial = compare_metric(obs("sales", "120", status="partial"), obs("sales", "100"))
    assert partial.status == "partial"


def test_compare_status_blocks_residual_values_marked_unavailable():
    result = compare_metric(obs("sales", "120", status="not_calculable"), obs("sales", "100"))
    assert result.status == "missing"
    assert result.warnings == ("incomplete_period",)


def test_derive_metric_rejects_missing_identity_or_observation_shapes():
    with pytest.raises(MetricQualityError, match="derived_metric_id_required"):
        derive_metric(" ", obs("spend", 1), obs("sales", 2))
    with pytest.raises(MetricQualityError, match="metric_observations_invalid"):
        derive_metric("acos", {"value": 1}, obs("sales", 2))


def test_observation_normalizes_identity_and_evidence_values():
    value = MetricObservation(" sales ", "2", "available", " account/mkt ", " 2026-12 ", " BRL ", (" ev-1 ", "ev-1"))
    assert value.metric_id == "sales"
    assert value.scope == "account/mkt"
    assert value.period == "2026-12"
    assert value.currency == "BRL"
    assert value.evidence_ids == ("ev-1",)


def test_observation_allows_finite_negative_metric_values():
    value = obs("contribution", "-10")
    assert value.value == Decimal("-10")


def test_observation_rejects_non_text_status_without_type_error():
    with pytest.raises(MetricQualityError, match="metric_status_invalid"):
        MetricObservation("sales", 2, [], "account/mkt", "2026-12", "BRL", ())
    normalized = MetricObservation("sales", 2, " available ", "account/mkt", "2026-12", "BRL", ())
    assert normalized.status == "available"


def test_compare_metric_rejects_invalid_observation_shapes():
    with pytest.raises(MetricQualityError, match="metric_observations_invalid"):
        compare_metric({"value": 1}, obs("sales", 2))


@pytest.mark.parametrize("kwargs", [
    {"metric_id": "", "value": "1"},
    {"metric_id": "x", "value": "NaN"},
    {"metric_id": "x", "value": True},
    {"metric_id": "x", "value": None, "status": "available"},
    {"metric_id": "x", "value": "1", "status": "bogus"},
])
def test_observation_contract_rejects_ambiguous_values(kwargs):
    with pytest.raises(MetricQualityError):
        values = {"status": "available", **kwargs}
        MetricObservation(scope="a", period="p", currency="BRL", evidence_ids=(), **values)
