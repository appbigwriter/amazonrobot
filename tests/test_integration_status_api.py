from __future__ import annotations

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {
    "operation_id": "integration-status-op",
    "account_id": "integration-account",
    "marketplace_id": "integration-market",
}


class IntegrationBackend:
    def __init__(self, *, error_code=None, checkpoint=None):
        self.audit = []
        self.error_code = error_code
        self.checkpoint = checkpoint

    def list_evidences(self, _context):
        return [{"source_type": "amazon:listings-items", "collected_at": "2026-12-09T12:00:00Z"},
                {"source_type": "manual:business_report", "collected_at": "2026-12-09T12:01:00Z"}]

    def get_checkpoint(self, _context, provider):
        assert provider == "amazon:listings"
        return self.checkpoint or {"status": "partial", "next_token": "opaque-secret-cursor", "items_seen": 15,
                                   "last_error_code": self.error_code}

    def health(self):
        return True

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)


def _auth(monkeypatch):
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "integration-status-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", SCOPE["marketplace_id"])
    return {"Authorization": "Bearer integration-status-token"}


def test_integration_status_returns_safe_progress_and_audits_without_cursor(monkeypatch):
    headers = _auth(monkeypatch)
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AMAZON_SP_API_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", SCOPE["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", SCOPE["marketplace_id"])
    backend = IntegrationBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/status", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["amazon"]["sync_status"] == "partial"
    assert body["amazon"]["items_seen"] == 15
    assert body["amazon"]["has_more"] is True
    assert body["amazon"]["mode"] == "read_only"
    assert body["amazon"]["write_mode"] == "not_supported"
    assert "sp_api_write_disabled_by_policy" in body["amazon"]["write_blockers"]
    event = next(item for item in backend.audit if item["action"] == "integration:status")
    assert event["metadata"]["items_seen"] == 15
    assert "opaque-secret-cursor" not in str(event)


def test_integration_status_denies_foreign_context_before_reads(monkeypatch):
    headers = _auth(monkeypatch)
    backend = IntegrationBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/status",
                              params={**SCOPE, "account_id": "foreign-account"}, headers=headers)
    assert response.status_code == 403
    assert backend.audit == []


def test_integration_status_marks_credentials_for_another_context_unconfigured(monkeypatch):
    headers = _auth(monkeypatch)
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AMAZON_SP_API_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", "other-seller")
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", SCOPE["marketplace_id"])
    backend = IntegrationBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/status", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["amazon"]["configured"] is False


def test_integration_status_marks_disallowed_endpoint_unconfigured(monkeypatch):
    headers = _auth(monkeypatch)
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AMAZON_SP_API_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", SCOPE["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", SCOPE["marketplace_id"])
    monkeypatch.setenv("AMAZON_SP_API_ENDPOINT", "https://example.invalid")
    backend = IntegrationBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/status", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["amazon"]["configured"] is False


def test_integration_status_marks_unknown_marketplace_unconfigured(monkeypatch):
    unknown_market = "unknown-market"
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "integration-status-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", unknown_market)
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AMAZON_SP_API_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", SCOPE["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", unknown_market)
    backend = IntegrationBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/status",
                              params={**SCOPE, "marketplace_id": unknown_market},
                              headers={"Authorization": "Bearer integration-status-token"})
    assert response.status_code == 200, response.text
    assert response.json()["amazon"]["configured"] is False


def test_integration_status_redacts_arbitrary_checkpoint_error_code(monkeypatch):
    headers = _auth(monkeypatch)
    backend = IntegrationBackend(error_code="database password=secret")
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/status", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["amazon"]["last_error_code"] == "sync_failed"
    assert "secret" not in response.text


def test_integration_status_fail_closes_malformed_checkpoint_progress(monkeypatch):
    headers = _auth(monkeypatch)
    backend = IntegrationBackend(checkpoint={
        "status": "unexpected", "next_token": 123, "items_seen": -5,
        "last_error_code": "checkpoint_corrupt",
    })
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/status", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    amazon = response.json()["amazon"]
    assert amazon["sync_status"] == "sync_failed"
    assert amazon["has_more"] is False
    assert amazon["items_seen"] == 0
    assert amazon["last_error_code"] == "checkpoint_corrupt"
