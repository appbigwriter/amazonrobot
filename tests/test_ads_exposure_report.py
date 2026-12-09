import pytest

from team_amazon.ads_exposure_report import AdsExposureReportError, build_ads_exposure_report


CONTEXT = {"account_id": "acct-1", "marketplace_id": "mkt-1"}
PERIOD = {"from": "2026-12-01", "to": "2026-12-07"}


def campaigns():
    return [
        {"campaign_id": "c-1", "account_id": "acct-1", "marketplace_id": "mkt-1", "currency": "BRL", "period": PERIOD,
         "status": "current", "observed_spend": "20", "reserved": "5", "observed_at": "2026-12-09T12:00:00Z", "source_ref": "ads-1"},
        {"campaign_id": "c-2", "account_id": "acct-1", "marketplace_id": "mkt-1", "currency": "BRL", "period": PERIOD,
         "status": "paused", "observed_spend": "10", "reserved": "2", "observed_at": "2026-12-09T12:00:00Z", "source_ref": "ads-2"},
    ]


def report(**overrides):
    value = {"report_id": "r-ads", "context": CONTEXT, "currency": "BRL", "period": PERIOD, "campaigns": campaigns()}
    value.update(overrides)
    return build_ads_exposure_report(**value)


def test_complete_report_separates_spend_and_reservation():
    result = report()
    assert result["status"] == "ready"
    assert result["known_spend"] == 30
    assert result["reserved"] == 7
    assert result["observed_exposure"] == 37
    assert result["available_exposure"] is None


def test_unknown_or_stale_campaign_makes_coverage_partial_without_zeroing():
    rows = campaigns()
    rows[0] = {**rows[0], "status": "unknown", "observed_spend": None}
    result = report(campaigns=rows)
    assert result["status"] == "partial"
    assert result["unknown_campaigns"] == ["c-1"]
    assert result["observed_exposure"] is None
    rows = campaigns()
    rows[1] = {**rows[1], "status": "stale"}
    assert report(campaigns=rows)["stale_campaigns"] == ["c-2"]


def test_missing_campaign_source_keeps_exposure_partial_and_unavailable():
    rows = campaigns()
    rows[0] = {**rows[0], "source_ref": " "}
    result = report(campaigns=rows)
    assert result["status"] == "partial"
    assert result["missing_source_campaigns"] == ["c-1"]
    assert result["observed_exposure"] is None
    assert result["coverage"] == "partial"


def test_currency_or_period_mismatch_blocks_aggregate():
    rows = campaigns()
    rows[1] = {**rows[1], "currency": "USD"}
    blocked = report(campaigns=rows)
    assert blocked["status"] == "blocked" and blocked["reason"] == "currency_mismatch"
    rows = campaigns()
    rows[1] = {**rows[1], "period": {"from": "2026-12-08", "to": "2026-12-14"}}
    blocked = report(campaigns=rows)
    assert blocked["status"] == "blocked" and blocked["reason"] == "period_mismatch"


def test_report_period_is_normalized_without_client_metadata():
    result = report(period={"from": "2026-12-01", "to": "2026-12-07", "secret": "do-not-return"})
    assert result["period"] == {"from": "2026-12-01", "to": "2026-12-07"}


def test_report_rejects_non_iso_period_dates():
    with pytest.raises(AdsExposureReportError, match="period_required"):
        report(period={"from": "2026-99-99", "to": "2026-99-99"})


def test_report_rejects_invalid_campaign_observation_timestamp():
    rows = campaigns()
    rows[0] = {**rows[0], "observed_at": "not-a-timestamp"}
    with pytest.raises(AdsExposureReportError, match="observed_at_invalid"):
        report(campaigns=rows)


def test_report_rejects_future_campaign_observation_timestamp():
    rows = campaigns()
    rows[0] = {**rows[0], "observed_at": "2099-01-01T00:00:00Z"}
    with pytest.raises(AdsExposureReportError, match="observed_at_future"):
        report(campaigns=rows)


def test_foreign_campaign_context_is_rejected_not_hidden():
    rows = campaigns()
    rows[0] = {**rows[0], "account_id": "other"}
    with pytest.raises(AdsExposureReportError, match="campaign_context_mismatch"):
        report(campaigns=rows)


@pytest.mark.parametrize("overrides,code", [
    ({"report_id": "", "context": CONTEXT, "currency": "BRL", "period": PERIOD, "campaigns": campaigns()}, "report_id_required"),
    ({"report_id": "r", "context": {}, "currency": "BRL", "period": PERIOD, "campaigns": campaigns()}, "report_context_required"),
    ({"report_id": "r", "context": CONTEXT, "currency": "BRL", "period": PERIOD, "campaigns": []}, "campaigns_required"),
])
def test_report_shapes_are_stable(overrides, code):
    with pytest.raises(AdsExposureReportError, match=code):
        build_ads_exposure_report(**overrides)
