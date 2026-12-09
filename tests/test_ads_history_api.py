from __future__ import annotations

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {"operation_id": "ads-history-op", "account_id": "ads-history-account", "marketplace_id": "ads-history-market"}


class AdsHistoryBackend:
    def __init__(self):
        self.audit = []
        self.evidences = [
            {"id": "ev-prepare", "source_type": "operator:limited-test", "collected_at": "2026-12-09T10:00:00Z",
             "metadata": {"test_id": "test-1", "status": "eligible_for_review", "budget": {"amount": "50"}}},
            {"id": "ev-monitor", "source_type": "operator:ads-monitoring", "collected_at": "2026-12-09T10:01:00Z",
             "metadata": {"test_id": "test-1", "adjustment": {"status": "blocked"}, "metrics": {"acos": 99}}},
            {"id": "ev-evaluate", "source_type": "operator:ads-evaluation", "collected_at": "2026-12-09T10:02:00Z",
             "metadata": {"test_id": "test-1", "status": "inconclusive", "version": "v1"}},
        ]

    def list_evidences(self, _context):
        return self.evidences

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)


def test_ads_history_is_contextual_and_excludes_raw_operational_payloads(monkeypatch):
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "ads-history-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", SCOPE["marketplace_id"])
    backend = AdsHistoryBackend()
    client = TestClient(create_app(WorkerPlatform(backend)))
    headers = {"Authorization": "Bearer ads-history-token"}
    response = client.get("/api/ads/limited-tests/test-1/history", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["external_mutation"] == "not_executed"
    assert [item["source_type"] for item in body["items"]] == [
        "operator:limited-test", "operator:ads-monitoring", "operator:ads-evaluation"]
    assert body["items"][1]["status"] == "blocked"
    assert "budget" not in body["items"][0]
    assert "metrics" not in body["items"][1]
    assert any(event["action"] == "ads:limited-test-history" for event in backend.audit)

    denied = client.get("/api/ads/limited-tests/test-1/history",
                        params={**SCOPE, "account_id": "foreign-account"}, headers=headers)
    assert denied.status_code == 403

