"""HTTP contract for the context-bound Ads exposure aggregate report."""

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


class AuditSink:
    def __init__(self):
        self.events = []

    def append_audit(self, _context, **kwargs):
        self.events.append(kwargs)


class ReportHistorySink(AuditSink):
    def list_audit_page(self, _context, *, limit=50, cursor=None, object_type=None, **_filters):
        assert object_type == "ads_exposure_report"
        events = [dict(event, id=f"report-event-{index}", occurred_at=f"2026-12-09T12:0{index}:00Z")
                  for index, event in enumerate(self.events)
                  if event.get("object_type") == object_type and event.get("action") == "ads:exposure-report"]
        offset = int(cursor or 0)
        page = events[offset:offset + limit]
        next_cursor = str(offset + len(page)) if offset + len(page) < len(events) else None
        return {"items": page, "next_cursor": next_cursor, "coverage": "complete"}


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
    assert event["metadata"] == {"campaign_count": 2, "coverage": "complete", "currency": "BRL",
                                  "period": {"from": "2026-12-01", "to": "2026-12-07"}}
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


def test_ads_exposure_report_history_is_redacted_and_paginated(monkeypatch):
    scope = {"operation_id": "ads-report-history-op", "account_id": "ads-report-history-account",
             "marketplace_id": "A2Q3Y263D00KWC"}
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "ads-report-history-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", scope["marketplace_id"])
    backend = ReportHistorySink()
    headers = {"Authorization": "Bearer ads-report-history-token"}

    with TestClient(create_app(WorkerPlatform(backend))) as client:
        first = client.post("/api/ads/exposure/report", json=_body(scope), headers=headers)
        second = client.post("/api/ads/exposure/report", json={**_body(scope), "report_id": "ads-report-2"}, headers=headers)
        assert first.status_code == 200 and second.status_code == 200
        page = client.get("/api/ads/exposure/reports/history", params={**scope, "limit": 1}, headers=headers)
        assert page.status_code == 200, page.text
        item = page.json()["items"][0]
        assert item["report_id"] == "ads-report-1"
        assert item["period"] == {"from": "2026-12-01", "to": "2026-12-07"}
        assert item["currency"] == "BRL"
        assert item["campaign_count"] == 2
        assert item["coverage"] == "complete"
        assert page.json()["next_cursor"] == "1"
        assert "campaigns" not in item
        assert "source_ref" not in repr(item)
        invalid_cursor = client.get("/api/ads/exposure/reports/history",
                                    params={**scope, "cursor": " "}, headers=headers)
        assert invalid_cursor.status_code == 400
        foreign = client.get("/api/ads/exposure/reports/history",
                             params={**scope, "account_id": "foreign-account"}, headers=headers)
        assert foreign.status_code == 403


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
