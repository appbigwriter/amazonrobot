import pytest

from team_amazon.result_reports import ResultReportError, build_comparison_report


def observation(**overrides):
    value = {"metric_id": "conversion", "scope": "acct-1/mkt-1", "period": "2026-12-01/2026-12-07",
             "source_ref": "report-1", "observed_at": "2026-12-09T10:00:00Z", "status": "available",
             "currency": "BRL", "value": 10, "evidence_refs": ["ev-observed"]}
    value.update(overrides)
    return value


def report(**overrides):
    value = {"report_id": "r-1", "context": {"account_id": "acct-1", "marketplace_id": "mkt-1"},
             "period": {"from": "2026-12-01", "to": "2026-12-14"}, "baseline": observation(value=10),
             "current": observation(value=12, period="2026-12-08/2026-12-14", source_ref="report-2"),
             "metric_ref": "conversion", "confounders": [], "evidence_refs": ["ev-report"]}
    value.update(overrides)
    return build_comparison_report(**value)


def test_compatible_report_exposes_formula_quality_and_delta_without_causality():
    result = report()
    assert result["status"] == "ready"
    assert result["classification"] == "supported"
    assert result["reason"] == "observed_change"
    assert result["next_action"] == "review alongside intervention history"
    assert result["delta"] == 2
    assert result["confounders"] == []
    assert result["comparison"]["delta"] == 2
    assert result["causal_claim"] is False
    assert result["export_scope"]["account_id"] == "acct-1"
    assert result["source_refs"] == ["report-1", "report-2"]
    assert result["statuses"] == ["available", "available"]
    assert result["observation_periods"] == ["2026-12-01/2026-12-07", "2026-12-08/2026-12-14"]
    assert result["status_counts"] == {"available": 2}
    assert result["observation_count"] == 2


def test_currency_mismatch_blocks_aggregate_with_limitation():
    result = report(current=observation(value=12, currency="USD"))
    assert result["status"] == "inconclusive"
    assert "incompatible_currency" in result["comparison"]["missing_data"]
    assert "incompatible_currency" in result["missing_data"]
    assert result["comparison"]["causal_claim"] is False


def test_stale_or_missing_observation_is_partial_not_zero():
    result = report(current=observation(status="stale", value=None))
    assert result["status"] == "inconclusive"
    assert result["coverage"] == "partial"
    assert "source_not_current" in result["limitations"]


def test_report_without_any_evidence_stays_inconclusive():
    result = report(baseline=observation(evidence_refs=[]),
                    current=observation(value=12, period="2026-12-08/2026-12-14", source_ref="report-2", evidence_refs=[]),
                    evidence_refs=[])
    assert result["status"] == "inconclusive"
    assert result["coverage"] == "partial"
    assert "evidence_refs" in result["missing_data"]
    assert result["comparison"]["causal_claim"] is False


def test_confounders_keep_observed_delta_inconclusive():
    result = report(confounders=["price_change"])
    assert result["status"] == "inconclusive"
    assert result["comparison"]["reason"] == "confounders_present"
    assert result["comparison"]["delta"] == 2


def test_scope_mismatch_is_not_combined():
    result = report(current=observation(value=12, scope="acct-2/mkt-1"))
    assert result["status"] == "inconclusive"
    assert "incompatible_scope" in result["comparison"]["missing_data"]


@pytest.mark.parametrize("kwargs,code", [
    ({"report_id": "", "context": {}, "period": {}, "baseline": observation(), "current": observation(), "metric_ref": "m", "confounders": [], "evidence_refs": []}, "report_id_required"),
    ({"report_id": "r", "context": {}, "period": {"from": "x", "to": "y"}, "baseline": observation(), "current": observation(), "metric_ref": "m", "confounders": [], "evidence_refs": []}, "report_context_required"),
])
def test_report_shape_errors_are_stable(kwargs, code):
    with pytest.raises(ResultReportError, match=code):
        build_comparison_report(**kwargs)


def test_report_normalizes_period_and_rejects_non_textual_dates():
    result = report(period={"from": " 2026-12-01 ", "to": "2026-12-14", "timezone": " UTC "})
    assert result["period"] == {"from": "2026-12-01", "to": "2026-12-14", "timezone": "UTC"}
    with pytest.raises(ResultReportError, match="report_period_required"):
        report(period={"from": 20261201, "to": "2026-12-14"})
    normalized = report(context={"account_id": " acct-1 ", "marketplace_id": "mkt-1"})
    assert normalized["context"] == {"account_id": "acct-1", "marketplace_id": "mkt-1"}
    with pytest.raises(ResultReportError, match="report_context_invalid"):
        report(context={"account_id": {"id": "acct-1"}})


def test_report_context_and_export_scope_are_independent_copies():
    result = report()
    result["context"]["account_id"] = "other"
    assert result["export_scope"]["account_id"] == "acct-1"
    nested = report(context={"account_id": "acct-1", "product_ids": ["p-1"]})
    nested["context"]["product_ids"].append("p-2")
    assert nested["export_scope"]["product_ids"] == ["p-1"]
    normalized_products = report(context={"account_id": "acct-1", "product_ids": [" p-1 ", "p-1"]})
    assert normalized_products["context"]["product_ids"] == ["p-1"]
    with pytest.raises(ResultReportError, match="report_context_invalid"):
        report(context={"account_id": "acct-1", "product_ids": [None]})


def test_report_normalizes_explicit_evidence_refs():
    result = report(evidence_refs=[" ev-report ", "ev-report", "ev-extra"])
    assert result["evidence_refs"] == ["ev-observed", "ev-report", "ev-extra"]


def test_report_validates_metric_and_confounders_before_quality_gate():
    with pytest.raises(ResultReportError, match="report_metric_required"):
        report(metric_ref="", current=observation(status="missing", value=None))
    with pytest.raises(ResultReportError, match="report_confounders_invalid"):
        report(confounders=[""], current=observation(status="missing", value=None))
