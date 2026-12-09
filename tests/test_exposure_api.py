"""Database-free HTTP contract for the server-side Ads exposure preview."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError


class AuditSink:
    def __init__(self):
        self.events = []

    def append_audit(self, _context, **kwargs):
        self.events.append(kwargs)

    def list_audit_page(self, _context, *, limit=50, cursor=None, object_type=None, **_filters):
        assert object_type == "ads_exposure"
        items = [dict(event, id=f"event-{index}", occurred_at=f"2026-12-09T12:0{index}:00Z")
                 for index, event in enumerate(self.events)
                 if event.get("object_type") == "ads_exposure" and event.get("action") == "ads:exposure-preview"]
        try:
            offset = int(cursor or 0)
        except (TypeError, ValueError):
            raise DomainError("cursor_invalid", "Cursor inválido.") from None
        page = items[offset:offset + limit]
        next_cursor = str(offset + len(page)) if offset + len(page) < len(items) else None
        return {"items": page, "next_cursor": next_cursor, "coverage": "complete"}


class PersistedExposureSink(AuditSink):
    def get_budget_envelope(self, _context, **_kwargs):
        return {"envelope_ref": "ads-daily", "version": 3, "limit_amount": "80.000000",
                "observed_spend": "20.000000", "pending_estimate": "2.000000",
                "reserved": "5.000000", "safety_margin": "1.000000",
                "policy_revision": "policy-persisted", "observed_spend_status": "known",
                "observed_spend_at": "2026-12-09T11:59:50+00:00", "spend_age_seconds": 10,
                "spend_tolerance_seconds": 60, "native_limit_verified": True,
                "monitoring_status": "current"}


def test_ads_exposure_preview_is_scoped_decimal_safe_and_read_only(monkeypatch):
    scope = {"operation_id": "exposure-op", "account_id": "exposure-account", "marketplace_id": "A2Q3Y263D00KWC"}
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "exposure-reader-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", scope["marketplace_id"])
    body = {"context": scope, "period": {"from": "2026-12-01", "to": "2026-12-31"},
            "limit": "100.00", "observed_spend": "20.00",
            "pending_estimates": [{"ref": "estimate-1", "amount": "10.25", "kind": "forecast"}],
            "reservations": [{"ref": "reserve-1", "amount": "5.00"}], "safety_margin": "10.00",
            "calculated_at": "2026-12-09T12:00:00Z", "policy_revision": "policy-v1",
            "current_policy_revision": "policy-v1", "native_limit_verified": True,
            "spend_age_seconds": 301, "tolerance_seconds": 300}
    headers = {"Authorization": "Bearer exposure-reader-token"}
    backend = AuditSink()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/ads/exposure/preview", json=body, headers=headers)
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["external_mutation"] is False
        assert result["snapshot"]["available_exposure"] == "54.75"
        assert result["freshness"]["status"] == "stale"
        assert result["freshness"]["increase_blocked"] is True
        assert any(event["action"] == "ads:exposure-preview" and event["result"] == "stale"
                   for event in backend.events)

        history = client.get("/api/ads/exposure/history", params={**scope, "limit": 10}, headers=headers)
        assert history.status_code == 200, history.text
        assert history.json()["items"][0]["policy_revision"] == "policy-v1"
        assert history.json()["items"][0]["increase_blocked"] is True
        assert history.json()["items"][0]["observed_spend_status"] == "known"
        assert history.json()["items"][0]["snapshot_status"] == "estimated"
        assert history.json()["items"][0]["native_limit_verified"] is True
        assert history.json()["items"][0]["budget_source"] == "operator_input"
        assert history.json()["items"][0]["budget_envelope_ref"] is None
        assert history.json()["items"][0]["risk_reasons"] == ["stale_spend"]
        assert history.json()["items"][0]["containment"] == "review_policy"
        assert history.json()["items"][0]["spend_age_seconds"] == 301
        assert history.json()["items"][0]["calculated_at"] == "2026-12-09T12:00:00Z"
        assert any(event["action"] == "ads:exposure-history"
                   and event["object_type"] == "ads_exposure_history" for event in backend.events)

        second_preview = client.post("/api/ads/exposure/preview",
                                     json={**body, "calculated_at": "2026-12-09T13:00:00Z"}, headers=headers)
        assert second_preview.status_code == 200, second_preview.text
        first_page = client.get("/api/ads/exposure/history", params={**scope, "limit": 1}, headers=headers)
        assert first_page.status_code == 200, first_page.text
        assert first_page.json()["next_cursor"] is not None
        second_page = client.get("/api/ads/exposure/history",
                                 params={**scope, "limit": 1, "cursor": first_page.json()["next_cursor"]},
                                 headers=headers)
        assert second_page.status_code == 200, second_page.text
        assert second_page.json()["items"][0]["calculated_at"] == "2026-12-09T13:00:00Z"
        assert second_page.json()["next_cursor"] is None
        foreign_history = client.get("/api/ads/exposure/history",
                                     params={**scope, "account_id": "foreign-account"}, headers=headers)
        assert foreign_history.status_code == 403
        invalid_history_cursor = client.get("/api/ads/exposure/history",
                                             params={**scope, "cursor": "not-a-cursor"}, headers=headers)
        assert invalid_history_cursor.status_code == 400
        assert invalid_history_cursor.json()["error"]["code"] == "cursor_invalid"
        invalid_history_limit = client.get("/api/ads/exposure/history",
                                            params={**scope, "limit": 101}, headers=headers)
        assert invalid_history_limit.status_code == 422

        duplicate = client.post("/api/ads/exposure/preview", json={**body, "reservations": [{"ref": "same", "amount": "1"}], "pending_estimates": [{"ref": "same", "amount": "1"}]}, headers=headers)
        assert duplicate.status_code == 400 and duplicate.json()["error"]["code"] == "duplicate_exposure_ref"
        foreign = client.post("/api/ads/exposure/preview", json={**body, "context": {**scope, "account_id": "foreign-account"}}, headers=headers)
        assert foreign.status_code == 403


def test_ads_exposure_history_service_rejects_unbounded_or_blank_cursor():
    platform = WorkerPlatform(AuditSink())
    with pytest.raises(DomainError) as invalid_limit:
        platform.ads_exposure_history(object(), limit=101)
    assert invalid_limit.value.code == "invalid_limit"
    with pytest.raises(DomainError) as invalid_cursor:
        platform.ads_exposure_history(object(), cursor=" ")
    assert invalid_cursor.value.code == "cursor_invalid"


def test_ads_exposure_preview_can_use_persisted_budget_without_trusting_client_values(monkeypatch):
    scope = {"operation_id": "exposure-persisted-op", "account_id": "exposure-persisted-account", "marketplace_id": "A2Q3Y263D00KWC"}
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "exposure-persisted-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", scope["marketplace_id"])
    body = {"context": scope, "period": {"from": "2026-12-01", "to": "2026-12-31"},
            "limit": "999", "observed_spend": "1", "pending_estimates": [], "reservations": [],
            "safety_margin": "0", "calculated_at": "2026-12-09T12:00:00Z", "policy_revision": "client-policy",
            "current_policy_revision": "policy-persisted", "native_limit_verified": False,
            "spend_age_seconds": 0, "tolerance_seconds": 3600, "budget_envelope_ref": "ads-daily",
            "budget_period_start": "2026-12-09", "budget_period_end": "2026-12-09"}
    backend = PersistedExposureSink()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/ads/exposure/preview", json=body,
                               headers={"Authorization": "Bearer exposure-persisted-token"})
        history = client.get("/api/ads/exposure/history", params={**scope, "limit": 10},
                             headers={"Authorization": "Bearer exposure-persisted-token"})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["source"] == "persisted_envelope"
    assert result["budget_envelope"]["envelope_ref"] == "ads-daily"
    assert result["snapshot"]["limit"] == "80.000000"
    assert result["snapshot"]["observed_spend"] == "20.000000"
    assert result["snapshot"]["available_exposure"] == "52.000000"
    assert result["freshness"]["status"] == "current"
    assert history.status_code == 200, history.text
    assert history.json()["items"][0]["budget_source"] == "persisted_envelope"
    assert history.json()["items"][0]["budget_envelope_ref"] == "ads-daily"
    preview_audit = next(event for event in backend.events if event["action"] == "ads:exposure-preview")
    assert preview_audit["metadata"]["budget_source"] == "persisted_envelope"
    assert preview_audit["metadata"]["risk_reasons"] == []
