from __future__ import annotations

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.amazon_read import AmazonReadError
from team_amazon.contracts import DomainError


SCOPE = {
    "operation_id": "amazon-import-api-op",
    "account_id": "amazon-import-account",
    "marketplace_id": "amazon-import-market",
}


class ImportBackend:
    def __init__(self):
        self.audit = []

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)


class ImportPlatform(WorkerPlatform):
    def __init__(self, backend: ImportBackend, *, error: Exception | None = None):
        super().__init__(backend)
        self.calls = []
        self.error = error

    def import_amazon(self, context, restart=False):
        self.calls.append((context, restart))
        if self.error:
            raise self.error
        return {
            "status": "partial", "imported_count": 2, "has_more": True,
            "products": [{"id": "p-1"}], "message": "fixture page",
        }

    def preview_amazon_import(self, context, restart=False):
        self.calls.append((context, restart))
        return {"status": "preview", "items_seen": 2, "new_count": 1,
                "update_count": 1, "conflict_count": 0, "conflicts": [],
                "has_more": False, "external_mutation": False}


def _auth(monkeypatch):
    monkeypatch.setenv("AUTHORITY_OPERATOR_TOKEN", "amazon-import-token")
    monkeypatch.setenv("AUTHORITY_OPERATOR_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", SCOPE["marketplace_id"])
    return {"Authorization": "Bearer amazon-import-token"}


def test_amazon_import_audits_safe_summary_and_restart(monkeypatch):
    headers = _auth(monkeypatch)
    backend = ImportBackend()
    platform = ImportPlatform(backend)
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/amazon/import",
                               json={"context": SCOPE, "restart": True}, headers=headers)
    assert response.status_code == 200, response.text
    assert platform.calls[0][0].account_id == SCOPE["account_id"]
    assert platform.calls[0][1] is True
    event = next(event for event in backend.audit if event["action"] == "amazon:listings-import")
    assert event["action"] == "amazon:listings-import"
    assert event["object_type"] == "amazon_import"
    assert event["result"] == "partial"
    assert event["metadata"] == {"restart": True, "imported_count": 2, "has_more": True}
    assert "products" not in event["metadata"]


def test_amazon_import_preview_is_read_only_and_audited(monkeypatch):
    headers = _auth(monkeypatch)
    backend = ImportBackend()
    platform = ImportPlatform(backend)
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/amazon/import/preview",
                               json={"context": SCOPE}, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["external_mutation"] is False
    event = next(event for event in backend.audit if event["action"] == "amazon:listings-import-preview")
    assert event["metadata"] == {"restart": False, "items_seen": 2, "new_count": 1,
                                  "update_count": 1, "conflict_count": 0, "has_more": False}


def test_amazon_import_denies_foreign_context_before_service(monkeypatch):
    headers = _auth(monkeypatch)
    backend = ImportBackend()
    platform = ImportPlatform(backend)
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/amazon/import", json={
            "context": {**SCOPE, "account_id": "foreign-account"},
        }, headers=headers)
    assert response.status_code == 403
    assert platform.calls == []
    assert backend.audit == []


def test_amazon_import_rejects_non_boolean_restart_before_service(monkeypatch):
    headers = _auth(monkeypatch)
    backend = ImportBackend()
    platform = ImportPlatform(backend)
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/amazon/import",
                               json={"context": SCOPE, "restart": "yes"}, headers=headers)
    assert response.status_code == 422
    assert platform.calls == []
    assert backend.audit == []


def test_amazon_import_audits_provider_failure_without_raw_message(monkeypatch):
    headers = _auth(monkeypatch)
    backend = ImportBackend()
    platform = ImportPlatform(backend, error=AmazonReadError("amazon_rate_limited", 429))
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/amazon/import", json={"context": SCOPE}, headers=headers)
    assert response.status_code == 502
    event = next(event for event in backend.audit if event["action"] == "amazon:listings-import")
    assert event["result"] == "failed"
    assert event["metadata"] == {"restart": False, "error_code": "amazon_rate_limited"}
    assert "429" not in str(event)


def test_amazon_import_redacts_arbitrary_provider_error_code(monkeypatch):
    headers = _auth(monkeypatch)
    backend = ImportBackend()
    platform = ImportPlatform(backend, error=AmazonReadError("token=super-secret", 502))
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/amazon/import", json={"context": SCOPE}, headers=headers)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "amazon_import_failed"
    assert "super-secret" not in response.text
    event = next(event for event in backend.audit if event["action"] == "amazon:listings-import")
    assert event["metadata"] == {"restart": False, "error_code": "amazon_import_failed"}


def test_amazon_import_audits_provider_validation_domain_error(monkeypatch):
    headers = _auth(monkeypatch)
    backend = ImportBackend()
    platform = ImportPlatform(backend, error=DomainError("amazon_invalid_page", "invalid fixture"))
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/amazon/import", json={"context": SCOPE}, headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "amazon_invalid_page"
    event = next(event for event in backend.audit if event["action"] == "amazon:listings-import")
    assert event["result"] == "failed"
    assert event["metadata"] == {"restart": False, "error_code": "amazon_invalid_page"}
