"""Ads preview stays conservative when the native limit is unverified."""

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


class UnverifiedEnvelopeSink:
    def __init__(self):
        self.events = []

    def get_budget_envelope(self, _context, **_kwargs):
        return {
            "envelope_ref": "ads-unverified", "version": 2,
            "limit_amount": "80.000000", "observed_spend": "20.000000",
            "pending_estimate": "2.000000", "reserved": "5.000000",
            "safety_margin": "1.000000", "policy_revision": "policy-persisted",
            "observed_spend_status": "known", "observed_spend_at": "2026-12-09T11:59:50+00:00",
            "spend_age_seconds": 10, "spend_tolerance_seconds": 60,
            "native_limit_verified": False, "monitoring_status": "current",
        }

    def append_audit(self, _context, **kwargs):
        self.events.append(kwargs)


def test_ads_preview_blocks_increase_when_persisted_native_limit_is_unverified(monkeypatch):
    scope = {"operation_id": "ads-unverified-op", "account_id": "ads-unverified-account",
             "marketplace_id": "A2Q3Y263D00KWC"}
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "ads-unverified-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", scope["marketplace_id"])
    body = {
        "context": scope, "period": {"from": "2026-12-01", "to": "2026-12-31"},
        "limit": "999", "observed_spend": "1", "pending_estimates": [], "reservations": [],
        "safety_margin": "0", "calculated_at": "2026-12-09T12:00:00Z",
        "policy_revision": "client-policy", "current_policy_revision": "policy-persisted",
        "native_limit_verified": False, "spend_age_seconds": 0, "tolerance_seconds": 3600,
        "budget_envelope_ref": "ads-unverified", "budget_period_start": "2026-12-09",
        "budget_period_end": "2026-12-09",
    }
    backend = UnverifiedEnvelopeSink()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/ads/exposure/preview", json=body,
                               headers={"Authorization": "Bearer ads-unverified-token"})

    assert response.status_code == 200, response.text
    freshness = response.json()["freshness"]
    assert freshness["status"] == "current"
    assert freshness["increase_blocked"] is True
    assert "native_limit_unverified" in freshness["reasons"]
    assert freshness["containment"] == "review_policy"
