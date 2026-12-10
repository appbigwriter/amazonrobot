from __future__ import annotations

import hashlib

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError


SCOPE = {
    "operation_id": "listing-draft-api-op",
    "account_id": "listing-draft-account",
    "marketplace_id": "listing-draft-market",
}


class DraftBackend:
    def __init__(self):
        self.audit = []

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)


class DraftPlatform(WorkerPlatform):
    def __init__(self, backend: DraftBackend, *, error: Exception | None = None):
        super().__init__(backend)
        self.error = error
        self.received_attributes = None

    def listing_draft(self, context, product_id, key, attributes=None):
        if self.error:
            raise self.error
        self.received_attributes = attributes
        return {"status": "draft", "product_id": product_id, "request_key": key,
                "draft": {"title": "Reviewable"}}


def _auth(monkeypatch):
    monkeypatch.setenv("AUTHORITY_OPERATOR_TOKEN", "listing-draft-token")
    monkeypatch.setenv("AUTHORITY_OPERATOR_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", SCOPE["marketplace_id"])
    return {"Authorization": "Bearer listing-draft-token"}


def test_listing_draft_audits_safe_preparation_metadata(monkeypatch):
    headers = _auth(monkeypatch)
    backend = DraftBackend()
    with TestClient(create_app(DraftPlatform(backend))) as client:
        response = client.post("/api/products/product-1/listing-draft",
                               json={"context": SCOPE, "idempotency_key": "draft-key"}, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "draft"
    event = next(item for item in backend.audit if item["action"] == "amazon:listing-draft")
    assert event["result"] == "prepared"
    assert event["metadata"] == {
        "idempotency_key_hash": hashlib.sha256(b"draft-key").hexdigest(), "status": "draft",
    }
    assert "draft-key" not in str(event)
    assert "title" not in str(event)


def test_listing_draft_accepts_dynamic_schema_attributes(monkeypatch):
    headers = _auth(monkeypatch)
    backend = DraftBackend()
    platform = DraftPlatform(backend)
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/products/product-1/listing-draft",
                               json={"context": SCOPE, "attributes": {"color": "blue"}}, headers=headers)
    assert response.status_code == 200
    assert platform.received_attributes == {"color": "blue"}


def test_listing_draft_audits_identity_failure_without_draft_content(monkeypatch):
    headers = _auth(monkeypatch)
    backend = DraftBackend()
    platform = DraftPlatform(backend, error=DomainError("amazon_listing_identity_mismatch", "invalid fixture"))
    with TestClient(create_app(platform)) as client:
        response = client.post("/api/products/product-1/listing-draft",
                               json={"context": SCOPE, "idempotency_key": "draft-key"}, headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "amazon_listing_identity_mismatch"
    event = next(item for item in backend.audit if item["action"] == "amazon:listing-draft")
    assert event["result"] == "failed"
    assert event["metadata"] == {
        "error_code": "amazon_listing_identity_mismatch",
        "idempotency_key_hash": hashlib.sha256(b"draft-key").hexdigest(),
    }
