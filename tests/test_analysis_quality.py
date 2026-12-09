from decimal import Decimal

import pytest

from team_amazon.analysis_quality import AnalysisQualityError, assess_series_quality, establish_baseline, evaluate_change


def observation(**overrides):
    value = {"metric_id": "sessions", "value": Decimal("100"), "status": "available", "scope": "acct/mkt/p1",
             "period": "2026-12", "source_ref": "report-1", "observed_at": "2026-12-09T10:00:00Z",
             "currency": "BRL", "evidence_refs": ["ev-1"]}
    value.update(overrides)
    return value


def test_quality_accepts_zero_and_preserves_metadata():
    result = assess_series_quality([observation(value=Decimal("0"))])
    assert result["status"] == "ready"
    assert result["coverage"] == "complete"
    assert result["evidence_refs"] == ["ev-1"]
    assert result["source_refs"] == ["report-1"]
    assert result["observed_at"] == ["2026-12-09T10:00:00Z"]
    assert result["statuses"] == ["available"]
    assert result["status_counts"] == {"available": 1}
    assert result["observation_count"] == 1


def test_quality_normalizes_metric_scope_and_currency_identity():
    result = assess_series_quality([
        observation(metric_id=" sessions ", scope=" acct/mkt/p1 ", currency=" BRL "),
        observation(metric_id="sessions", scope="acct/mkt/p1", currency="BRL", source_ref="report-2", observed_at="2026-12-09T11:00:00Z"),
    ])
    assert result["status"] == "ready"
    assert result["metric_ids"] == ["sessions"]
    assert result["scopes"] == ["acct/mkt/p1"]
    assert result["currencies"] == ["BRL"]
    status = assess_series_quality([observation(status=" available ")])
    assert status["statuses"] == ["available"] and status["status"] == "ready"


def test_quality_blocks_exact_duplicate_observations():
    result = assess_series_quality([observation(), observation()])
    assert result["status"] == "inconclusive"
    assert "duplicate_observation" in result["missing_data"]
    revised = assess_series_quality([
        observation(), observation(observed_at="2026-12-09T11:00:00Z")
    ])
    assert revised["status"] == "inconclusive"
    assert "source_revised" in revised["missing_data"]


def test_quality_blocks_missing_stale_currency_or_scope_mixes():
    missing = assess_series_quality([observation(value=None, status="missing")])
    assert missing["status"] == "inconclusive"
    assert "incomplete_observation" in missing["missing_data"]
    mixed = assess_series_quality([observation(), observation(scope="other", currency="USD")])
    assert "incompatible_scope" in mixed["missing_data"]
    assert "incompatible_currency" in mixed["missing_data"]
    metric_mix = assess_series_quality([observation(), observation(metric_id="orders")])
    assert metric_mix["status"] == "inconclusive"
    assert "incompatible_metric" in metric_mix["missing_data"]
    assert metric_mix["metric_ids"] == ["orders", "sessions"]
    estimated = assess_series_quality([observation(status="estimated")])
    assert estimated["status"] == "inconclusive"
    assert "estimated_observation" in estimated["missing_data"]
    currency_missing = assess_series_quality([observation(), observation(currency=None)])
    assert currency_missing["status"] == "inconclusive"
    assert "incompatible_currency" in currency_missing["missing_data"]


def test_quality_blocks_period_mixes_and_available_without_value():
    mixed = assess_series_quality([observation(), observation(period="2026-11")])
    assert mixed["status"] == "inconclusive"
    assert "incompatible_period" in mixed["missing_data"]
    incomplete = assess_series_quality([observation(value=None, status="available")])
    assert incomplete["status"] == "inconclusive"
    assert "incomplete_observation" in incomplete["missing_data"]
    compatible_pair = assess_series_quality(
        [observation(), observation(period="2026-11")], require_compatible_period=False
    )
    assert compatible_pair["status"] == "ready"


@pytest.mark.parametrize("observed_at,code", [
    ("later", "observed_at_invalid"),
    ("2099-01-01T00:00:00Z", "observed_at_future"),
])
def test_quality_rejects_invalid_or_future_observation_timestamps(observed_at, code):
    with pytest.raises(AnalysisQualityError, match=code):
        assess_series_quality([observation(observed_at=observed_at)])


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), "100"])
def test_quality_rejects_invalid_observed_values(value):
    with pytest.raises(AnalysisQualityError, match="observation_value_invalid"):
        assess_series_quality([observation(value=value)])


def test_baseline_requires_history_and_fixes_filters():
    ready = establish_baseline(baseline_ref="base-1", period={"from": "2026-11-01", "to": "2026-11-30", "timezone": "UTC"}, metric_refs=["sessions", "orders"], history_available=True)
    assert ready["status"] == "ready"
    pending = establish_baseline(baseline_ref="base-2", period={"from": "2026-11-01", "to": "2026-11-30", "timezone": "UTC"}, metric_refs=["sessions"], history_available=False)
    assert pending["status"] == "inconclusive"
    assert "historical_period" in pending["missing_data"]
    normalized = establish_baseline(
        baseline_ref=" base-3 ",
        period={"from": " 2026-11-01 ", "to": "2026-11-30", "timezone": " UTC "},
        metric_refs=[" sessions ", "sessions"], history_available=True, event_refs=[" event-1 ", "event-1"],
        evidence_refs=[" evidence-2 ", "evidence-1", "evidence-2"],
    )
    assert normalized["baseline_ref"] == "base-3"
    assert normalized["period"] == {"from": "2026-11-01", "to": "2026-11-30", "timezone": "UTC"}
    assert normalized["metric_refs"] == ["sessions"]
    assert normalized["event_refs"] == ["event-1"]
    assert normalized["evidence_refs"] == ["evidence-2", "evidence-1"]


def test_baseline_rejects_invalid_evidence_refs():
    with pytest.raises(AnalysisQualityError, match="evidence_refs_invalid"):
        establish_baseline(
            baseline_ref="base", period={"from": "2026-11-01", "to": "2026-11-30", "timezone": "UTC"},
            metric_refs=["sessions"], history_available=True, evidence_refs=[None],
        )


@pytest.mark.parametrize("period", [
    {"from": "", "to": "2026-11-30", "timezone": "UTC"},
    {"from": "2026-11-01", "to": " ", "timezone": "UTC"},
    {"from": "2026-11-01", "to": "2026-11-30", "timezone": ""},
    {"from": "2026-11-01", "timezone": "UTC"},
])
def test_baseline_rejects_blank_or_missing_period_fields(period):
    with pytest.raises(AnalysisQualityError, match="baseline_period_required"):
        establish_baseline(baseline_ref="base", period=period, metric_refs=["sessions"], history_available=True)


@pytest.mark.parametrize("period", [
    {"from": "2026-99-01", "to": "2026-11-30", "timezone": "UTC"},
    {"from": "2026-12-01", "to": "2026-11-30", "timezone": "UTC"},
])
def test_baseline_rejects_invalid_or_inverted_period_window(period):
    with pytest.raises(AnalysisQualityError, match="baseline_period_invalid"):
        establish_baseline(baseline_ref="base", period=period, metric_refs=["sessions"], history_available=True)


def test_change_with_confounders_is_inconclusive_not_causal():
    result = evaluate_change(baseline={"value": Decimal("100"), "currency": "BRL", "scope": "a"}, current={"value": Decimal("80"), "currency": "BRL", "scope": "a"}, metric_ref="sessions", confounders=["stockout"], evidence_refs=["ev-before", "ev-after"])
    assert result["classification"] == "inconclusive"
    assert result["reason"] == "confounders_present"
    assert result["causal_claim"] is False


def test_change_merges_observation_evidence_refs_and_validates_them():
    result = evaluate_change(
        baseline={"value": Decimal("100"), "currency": "BRL", "scope": "a", "evidence_refs": ["base", "shared"]},
        current={"value": Decimal("80"), "currency": "BRL", "scope": "a", "evidence_refs": ["shared", "current"]},
        metric_ref="sessions", confounders=[], evidence_refs=["request", "base"],
    )
    assert result["evidence_refs"] == ["request", "base", "shared", "current"]
    with pytest.raises(AnalysisQualityError, match="evidence_refs_invalid"):
        evaluate_change(
            baseline={"value": 1, "currency": "BRL", "scope": "a", "evidence_refs": [None]},
            current={"value": 2, "currency": "BRL", "scope": "a"},
            metric_ref="sessions", confounders=[], evidence_refs=[],
        )


def test_reference_sets_are_sorted_for_reproducible_outputs():
    baseline = establish_baseline(
        baseline_ref="base", period={"from": "2026-11-01", "to": "2026-11-30", "timezone": "UTC"},
        metric_refs={"orders", "sessions"}, history_available=True, event_refs={"event-2", "event-1"},
    )
    assert baseline["metric_refs"] == ["orders", "sessions"]
    assert baseline["event_refs"] == ["event-1", "event-2"]


def test_compatible_change_is_observed_only_and_currency_scope_mismatch_blocks():
    result = evaluate_change(baseline={"value": Decimal("100"), "currency": "BRL", "scope": "a"}, current={"value": Decimal("120"), "currency": "BRL", "scope": "a"}, metric_ref="orders", confounders=[], evidence_refs=["ev"])
    assert result["classification"] == "supported"
    assert result["delta"] == Decimal("20")
    assert result["causal_claim"] is False
    mismatch = evaluate_change(baseline={"value": 100, "currency": "BRL", "scope": "a"}, current={"value": 120, "currency": "USD", "scope": "a"}, metric_ref="orders", confounders=[], evidence_refs=[])
    assert mismatch["reason"] == "incompatible_currency"


def test_change_direction_mismatch_stays_inconclusive():
    result = evaluate_change(baseline={"value": Decimal("100"), "currency": "BRL", "scope": "a"},
                             current={"value": Decimal("120"), "currency": "BRL", "scope": "a"},
                             metric_ref="orders", confounders=[], evidence_refs=["ev"], direction="down")
    assert result["classification"] == "inconclusive"
    assert result["reason"] == "direction_mismatch"
    assert result["observed_direction"] == "up" and result["expected_direction"] == "down"
    assert result["causal_claim"] is False
    normalized = evaluate_change(
        baseline={"value": 100, "currency": "BRL", "scope": "a"},
        current={"value": 80, "currency": "BRL", "scope": "a"},
        metric_ref="orders", confounders=[], evidence_refs=[], direction=" down ",
    )
    assert normalized["classification"] == "supported"


def test_analysis_rejects_non_text_status_and_direction_without_type_error():
    with pytest.raises(AnalysisQualityError, match="observation_status_invalid"):
        assess_series_quality([observation(status=[])])
    with pytest.raises(AnalysisQualityError, match="direction_invalid"):
        evaluate_change(
            baseline={"value": 1, "currency": "BRL", "scope": "a"},
            current={"value": 2, "currency": "BRL", "scope": "a"},
            metric_ref="sessions", confounders=[], evidence_refs=[], direction=[],
        )


def test_change_metric_identity_mismatch_stays_inconclusive():
    mismatch = evaluate_change(
        baseline={"metric_id": "sessions", "value": Decimal("100"), "currency": "BRL", "scope": "a"},
        current={"metric_id": "orders", "value": Decimal("120"), "currency": "BRL", "scope": "a"},
        metric_ref="sessions", confounders=[], evidence_refs=[],
    )
    assert mismatch["classification"] == "inconclusive"
    assert mismatch["reason"] == "incompatible_metric"
    with pytest.raises(AnalysisQualityError, match="metric_identity_invalid"):
        evaluate_change(
            baseline={"metric_id": {"id": "sessions"}, "value": 1, "currency": "BRL", "scope": "a"},
            current={"value": 2, "currency": "BRL", "scope": "a"},
            metric_ref="sessions", confounders=[], evidence_refs=[],
        )


def test_change_normalizes_context_identity_before_comparison():
    result = evaluate_change(
        baseline={"metric_id": " sessions ", "value": 100, "currency": " BRL ", "scope": " account/a "},
        current={"metric_id": "sessions", "value": 120, "currency": "BRL", "scope": "account/a"},
        metric_ref="sessions", confounders=[], evidence_refs=[],
    )
    assert result["classification"] == "supported"
    with pytest.raises(AnalysisQualityError, match="currency_invalid"):
        evaluate_change(
            baseline={"value": 1, "currency": {"code": "BRL"}, "scope": "a"},
            current={"value": 2, "currency": "BRL", "scope": "a"},
            metric_ref="sessions", confounders=[], evidence_refs=[],
        )


def test_change_without_scope_stays_inconclusive():
    result = evaluate_change(
        baseline={"value": 1, "currency": "BRL"}, current={"value": 2, "currency": "BRL"},
        metric_ref="sessions", confounders=[], evidence_refs=[],
    )
    assert result["classification"] == "inconclusive"
    assert result["reason"] == "missing_scope"


@pytest.mark.parametrize("status,reason", [
    ("stale", "source_not_current"),
    ("partial", "source_not_current"),
    ("estimated", "estimated_observation"),
    ("missing", "incomplete_observation"),
])
def test_change_respects_observation_quality_status(status, reason):
    result = evaluate_change(
        baseline={"value": 1, "currency": "BRL", "scope": "a", "status": status},
        current={"value": 2, "currency": "BRL", "scope": "a", "status": "available"},
        metric_ref="sessions", confounders=[], evidence_refs=[],
    )
    assert result["classification"] == "inconclusive"
    assert result["reason"] == reason


def test_change_normalizes_quality_status_whitespace():
    result = evaluate_change(
        baseline={"value": 1, "currency": "BRL", "scope": "a", "status": " stale "},
        current={"value": 2, "currency": "BRL", "scope": "a", "status": "available"},
        metric_ref="sessions", confounders=[], evidence_refs=[],
    )
    assert result["reason"] == "source_not_current"


def test_change_rejects_invalid_observation_status():
    with pytest.raises(AnalysisQualityError, match="observation_status_invalid"):
        evaluate_change(
            baseline={"value": 1, "currency": "BRL", "scope": "a", "status": []},
            current={"value": 2, "currency": "BRL", "scope": "a"},
            metric_ref="sessions", confounders=[], evidence_refs=[],
        )


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), "100"])
def test_change_rejects_non_finite_or_non_numeric_values(value):
    with pytest.raises(AnalysisQualityError, match="change_value_invalid"):
        evaluate_change(
            baseline={"value": value, "currency": "BRL", "scope": "a"},
            current={"value": 100, "currency": "BRL", "scope": "a"},
            metric_ref="sessions", confounders=[], evidence_refs=[],
        )


def test_change_rejects_blank_confounders_and_deduplicates_labels():
    with pytest.raises(AnalysisQualityError, match="confounders_invalid"):
        evaluate_change(baseline={"value": 1, "currency": "BRL", "scope": "a"},
                        current={"value": 2, "currency": "BRL", "scope": "a"}, metric_ref="sessions",
                        confounders=[""], evidence_refs=[])
    result = evaluate_change(baseline={"value": 1, "currency": "BRL", "scope": "a"},
                             current={"value": 2, "currency": "BRL", "scope": "a"}, metric_ref="sessions",
                             confounders=[" stockout ", "stockout"], evidence_refs=[])
    assert result["confounders"] == ["stockout"]


@pytest.mark.parametrize("kwargs,code", [
    ({"observations": []}, "observations_required"),
    ({"observations": [{"metric_id": "x", "status": "bad"}]}, "observation_status_invalid"),
])
def test_analysis_contract_rejects_invalid_inputs(kwargs, code):
    with pytest.raises(AnalysisQualityError, match=code):
        assess_series_quality(**kwargs)


def test_analysis_contract_rejects_invalid_refs_and_history_flag():
    with pytest.raises(AnalysisQualityError, match="evidence_refs_invalid"):
        assess_series_quality([observation(evidence_refs=["ev-1", 2])])
    with pytest.raises(AnalysisQualityError, match="event_refs_invalid"):
        establish_baseline(baseline_ref="base", period={"from": "2026-11-01", "to": "2026-11-30", "timezone": "UTC"},
                           metric_refs=["sessions"], history_available=True, event_refs=[None])
    with pytest.raises(AnalysisQualityError, match="history_available_invalid"):
        establish_baseline(baseline_ref="base", period={"from": "2026-11-01", "to": "2026-11-30", "timezone": "UTC"},
                           metric_refs=["sessions"], history_available=1)
    with pytest.raises(AnalysisQualityError, match="currency_invalid"):
        assess_series_quality([observation(currency={"code": "BRL"})])
