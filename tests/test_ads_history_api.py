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
             "metadata": {"test_id": "test-1", "adjustment": {"status": "blocked"}, "metrics": {"acos": 99},
                          "stop_evaluation": {"status": "triggered", "triggered": ["acos_gt_40"],
                                               "missing_data": ["metric:stock"]},
                          "monitor": {"status": "stale", "policy_revision": "policy-v1",
                                       "reasons": ["spend_stale"], "increase_blocked": True,
                                       "containment": "propose_authorized_review"},
                          "budget_source": "persisted_envelope", "budget_envelope": {"envelope_ref": "ads-daily", "native_limit_verified": False}}},
            {"id": "ev-evaluate", "source_type": "operator:ads-evaluation", "collected_at": "2026-12-09T10:02:00Z",
             "metadata": {"test_id": "test-1", "status": "inconclusive", "result": "inconclusive",
                          "decision": "collect_more_data_or_review", "missing_data": ["sample_size"],
                          "causal_claim": False, "version": "v1",
                          "baseline_linked": True, "costs_linked": True, "cost_evidence_refs": ["cost-1"]}},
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
    assert body["items"][1]["budget_source"] == "persisted_envelope"
    assert body["items"][1]["budget_envelope_ref"] == "ads-daily"
    assert body["items"][1]["native_limit_verified"] is False
    assert body["items"][1]["stop_status"] == "triggered"
    assert body["items"][1]["stop_triggered"] == ["acos_gt_40"]
    assert body["items"][1]["stop_missing_data"] == ["metric:stock"]
    assert body["items"][1]["monitor_status"] == "stale"
    assert body["items"][1]["monitor_policy_revision"] == "policy-v1"
    assert body["items"][1]["monitor_risk_reasons"] == ["spend_stale"]
    assert body["items"][1]["increase_blocked"] is True
    assert body["items"][1]["containment"] == "propose_authorized_review"
    assert body["items"][2]["baseline_linked"] is True
    assert body["items"][2]["costs_linked"] is True
    assert body["items"][2]["cost_evidence_count"] == 1
    assert body["items"][2]["evaluation_result"] == "inconclusive"
    assert body["items"][2]["evaluation_decision"] == "collect_more_data_or_review"
    assert body["items"][2]["evaluation_missing_data"] == ["sample_size"]
    assert body["items"][2]["causal_claim"] is False
    assert "budget" not in body["items"][0]
    assert "metrics" not in body["items"][1]
    assert "stop_evaluation" not in body["items"][1]
    assert body["next_cursor"] is None
    assert any(event["action"] == "ads:limited-test-history" for event in backend.audit)

    first_page = client.get("/api/ads/limited-tests/test-1/history",
                            params={**SCOPE, "limit": 2}, headers=headers)
    assert first_page.status_code == 200, first_page.text
    assert len(first_page.json()["items"]) == 2
    assert first_page.json()["next_cursor"] == 2
    second_page = client.get("/api/ads/limited-tests/test-1/history",
                             params={**SCOPE, "limit": 2, "cursor": 2}, headers=headers)
    assert second_page.status_code == 200, second_page.text
    assert len(second_page.json()["items"]) == 1
    assert second_page.json()["next_cursor"] is None

    invalid_limit = client.get("/api/ads/limited-tests/test-1/history",
                               params={**SCOPE, "limit": 101}, headers=headers)
    assert invalid_limit.status_code == 422

    denied = client.get("/api/ads/limited-tests/test-1/history",
                        params={**SCOPE, "account_id": "foreign-account"}, headers=headers)
    assert denied.status_code == 403

