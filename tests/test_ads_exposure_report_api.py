"""HTTP contract for the context-bound Ads exposure aggregate report."""

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


class AuditSink:
    def __init__(self):
        self.events = []

    def append_audit(self, _context, **kwargs):
        self.events.append(kwargs)


def _body(scope):
    period = {"from": "2026-12-01", "to": "2026-12-07"}
    return {
        "context": scope,
        "report_id": "ads-report-1",
        "currency": "BRL",
        "period": period,
        "campaigns": [
            {"campaign_id": "c-1", "account_id": scope["account_id"],
             "marketplace_id": scope["marketplace_id"], "currency": "BRL",
             "period": period, "status": "current", "observed_spend": "20.00",
             "reserved": "5.00", "source_ref": "ads-source-1"},
            {"campaign_id": "c-2", "account_id": scope["account_id"],
             "marketplace_id": scope["marketplace_id"], "currency": "BRL",
             "period": period, "status": "paused", "observed_spend": "10.00",
             "reserved": "2.00", "source_ref": "ads-source-2"},
        ],
    }


def test_ads_exposure_report_is_scoped_decimal_safe_and_read_only(monkeypatch):
    scope = {"operation_id": "ads-report-op", "account_id": "ads-report-account",
             "marketplace_id": "A2Q3Y263D00KWC"}
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "ads-report-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", scope["marketplace_id"])
    backend = AuditSink()

    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/ads/exposure/report", json=_body(scope),
                               headers={"Authorization": "Bearer ads-report-token"})

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "ready"
    assert result["known_spend"] == "30.00"
    assert result["reserved"] == "7.00"
    assert result["observed_exposure"] == "37.00"
    assert result["external_mutation"] is False
    event = next(item for item in backend.events if item["action"] == "ads:exposure-report")
    assert event["metadata"] == {"campaign_count": 2, "coverage": "complete", "currency": "BRL"}
    assert "c-1" not in repr(event)
    assert "ads-source-1" not in repr(event)


def test_ads_exposure_report_rejects_campaign_outside_context(monkeypatch):
    scope = {"operation_id": "ads-report-scope-op", "account_id": "ads-report-scope-account",
             "marketplace_id": "A2Q3Y263D00KWC"}
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "ads-report-scope-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", scope["marketplace_id"])
    body = _body(scope)
    body["campaigns"][0]["account_id"] = "foreign-account"

    with TestClient(create_app(WorkerPlatform(AuditSink()))) as client:
        response = client.post("/api/ads/exposure/report", json=body,
                               headers={"Authorization": "Bearer ads-report-scope-token"})

    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "ads_exposure_report_invalid"


def test_ads_exposure_report_rejects_currency_not_bound_to_marketplace(monkeypatch):
    scope = {"operation_id": "ads-report-currency-op", "account_id": "ads-report-currency-account",
             "marketplace_id": "A2Q3Y263D00KWC"}
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "ads-report-currency-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", scope["marketplace_id"])
    body = {**_body(scope), "currency": "USD"}

    with TestClient(create_app(WorkerPlatform(AuditSink()))) as client:
        response = client.post("/api/ads/exposure/report", json=body,
                               headers={"Authorization": "Bearer ads-report-currency-token"})

    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "ads_exposure_currency_mismatch"
