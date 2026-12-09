from __future__ import annotations

from fastapi.testclient import TestClient

from team_amazon.amazon_schema import AmazonSchemaError
from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError


SCOPE = {
    "operation_id": "requirements-api-op",
    "account_id": "requirements-api-account",
    "marketplace_id": "requirements-api-market",
}


class RequirementsBackend:
    def __init__(self):
        self.calls = []
        self.audit = []

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)


class RequirementsPlatform(WorkerPlatform):
    def __init__(self, backend: RequirementsBackend, *, error: Exception | None = None):
        super().__init__(backend)
        self.backend = backend
        self.error = error

    def category_requirements(self, context, product_id):
        if self.error:
            raise self.error
        self.backend.calls.append((context, product_id))
        return {
            "status": "requirements_available", "product_id": product_id,
            "product_type": "SHIRT", "required_fields": ["brand"],
            "missing_fields": ["brand"], "schema_version": "v-1",
            "evidence_id": "ev-schema", "checked_at": "2026-12-09T12:00:00Z",
            "validation_scope": "top_level_required_fields",
            "warnings": ["review schema conditions"],
        }


def _auth(monkeypatch):
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "requirements-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", SCOPE["marketplace_id"])
    return {"Authorization": "Bearer requirements-token"}


def test_category_requirements_route_is_contextual_and_returns_provenance(monkeypatch):
    headers = _auth(monkeypatch)
    backend = RequirementsBackend()
    with TestClient(create_app(RequirementsPlatform(backend))) as client:
        response = client.get("/api/products/product-1/requirements",
                              params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["evidence_id"] == "ev-schema"
    assert backend.calls[0][0].account_id == SCOPE["account_id"]
    assert backend.calls[0][1] == "product-1"
    assert backend.audit[0]["action"] == "amazon:category-requirements"
    assert backend.audit[0]["metadata"] == {
        "product_type": "SHIRT", "schema_version": "v-1", "evidence_id": "ev-schema",
        "required_count": 1, "missing_count": 1,
    }
    assert "required_fields" not in backend.audit[0]["metadata"]


def test_category_requirements_route_denies_foreign_context_before_service(monkeypatch):
    headers = _auth(monkeypatch)
    backend = RequirementsBackend()
    platform = RequirementsPlatform(backend)
    with TestClient(create_app(platform)) as client:
        response = client.get("/api/products/product-1/requirements",
                              params={**SCOPE, "account_id": "foreign-account"}, headers=headers)
    assert response.status_code == 403
    assert backend.calls == []


def test_category_requirements_route_sanitizes_schema_connector_errors(monkeypatch):
    headers = _auth(monkeypatch)
    backend = RequirementsBackend()
    platform = RequirementsPlatform(backend, error=AmazonSchemaError("amazon_schema_missing_access", 403))
    with TestClient(create_app(platform)) as client:
        response = client.get("/api/products/product-1/requirements",
                              params=SCOPE, headers=headers)
    assert response.status_code == 502
    body = response.json()
    assert body["error"]["code"] == "amazon_schema_missing_access"
    assert "403" not in body["error"]["message"]
    event = next(item for item in backend.audit if item["action"] == "amazon:category-requirements")
    assert event["result"] == "failed"
    assert event["metadata"] == {"error_code": "amazon_schema_missing_access"}


def test_category_requirements_route_audits_provider_validation_domain_error(monkeypatch):
    headers = _auth(monkeypatch)
    backend = RequirementsBackend()
    platform = RequirementsPlatform(backend, error=DomainError("amazon_listing_identity_mismatch", "invalid fixture"))
    with TestClient(create_app(platform)) as client:
        response = client.get("/api/products/product-1/requirements",
                              params=SCOPE, headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "amazon_listing_identity_mismatch"
    event = next(item for item in backend.audit if item["action"] == "amazon:category-requirements")
    assert event["result"] == "failed"
    assert event["metadata"] == {"error_code": "amazon_listing_identity_mismatch"}
