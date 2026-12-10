from __future__ import annotations

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {
    "operation_id": "integration-capabilities-op",
    "account_id": "integration-capabilities-account",
    "marketplace_id": "A2Q3Y263D00KWC",
}


class CapabilitiesBackend:
    def __init__(self):
        self.audit = []

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)


def _auth(monkeypatch):
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "integration-capabilities-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", SCOPE["marketplace_id"])
    return {"Authorization": "Bearer integration-capabilities-token"}


def _amazon_env(monkeypatch, *, seller_id=SCOPE["account_id"], marketplace_id=SCOPE["marketplace_id"]):
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AMAZON_SP_API_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", seller_id)
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", marketplace_id)


def test_capabilities_returns_read_only_limits_and_audits_without_external_call(monkeypatch):
    headers = _auth(monkeypatch)
    _amazon_env(monkeypatch)
    backend = CapabilitiesBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["coverage"] == "configured"
    assert body["external_mutation"] is False
    capability = body["items"][0]
    assert capability["read_mode"] == "read_only"
    assert capability["write_mode"] == "not_supported"
    assert capability["verification_mode"] == "configuration_only"
    assert capability["source"] == "amazon_sp_api"
    assert capability["requirements"] == ["seller_id", "marketplace_id", "credentials"]
    assert capability["validated_at"] is None
    assert capability["evidence_id"] is None
    assert capability["limitations"] == [
        "external_connection_not_tested",
        "external_write_not_supported",
    ]
    assert capability["constraints"] == {
        "page_size": 20, "max_pages_per_call": 20, "external_mutation": False,
    }
    assert backend.audit[0]["action"] == "integration:capabilities"
    assert backend.audit[0]["metadata"]["read_mode"] == "read_only"


def test_capabilities_marks_other_context_configuration_unavailable(monkeypatch):
    headers = _auth(monkeypatch)
    _amazon_env(monkeypatch, seller_id="other-seller")
    backend = CapabilitiesBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    capability = response.json()["items"][0]
    assert response.json()["coverage"] == "unavailable"
    assert capability["configured"] is False
    assert capability["read_mode"] == "unavailable"
    assert capability["alternative"] == "assisted_import"


def test_capabilities_exposes_controlled_listings_write_gate(monkeypatch):
    headers = _auth(monkeypatch)
    _amazon_env(monkeypatch)
    monkeypatch.setenv("AMAZON_SP_API_WRITE_ENABLED", "true")
    monkeypatch.setenv("AMAZON_SP_API_AWS_ACCESS_KEY", "akid")
    monkeypatch.setenv("AMAZON_SP_API_AWS_SECRET_KEY", "secret-key")
    backend = CapabilitiesBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    write_capability = next(item for item in response.json()["items"] if item["id"] == "amazon:listings-write")
    assert write_capability["configured"] is True
    assert write_capability["write_mode"] == "controlled"
    assert write_capability["verification_mode"] == "approval_and_reconciliation"
    assert write_capability["constraints"] == {"external_mutation": True, "requires_execute_external": True}
    assert "approval_reference_required" in write_capability["limitations"]
    assert write_capability["blockers"] == []


def test_capabilities_explains_each_listings_write_blocker(monkeypatch):
    headers = _auth(monkeypatch)
    _amazon_env(monkeypatch)
    monkeypatch.setenv("AMAZON_SP_API_WRITE_ENABLED", "true")
    backend = CapabilitiesBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    write_capability = next(item for item in response.json()["items"] if item["id"] == "amazon:listings-write")
    assert write_capability["write_mode"] == "credentials_missing"
    assert write_capability["blockers"] == ["aws_sigv4_keys_missing"]
    assert write_capability["limitations"] == ["aws_sigv4_keys_missing"]


def test_capabilities_reports_sp_api_and_context_blockers(monkeypatch):
    headers = _auth(monkeypatch)
    monkeypatch.setenv("AMAZON_SP_API_WRITE_ENABLED", "true")
    monkeypatch.setenv("AMAZON_SP_API_AWS_ACCESS_KEY", "akid")
    monkeypatch.setenv("AMAZON_SP_API_AWS_SECRET_KEY", "secret-key")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", "other-seller")
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", SCOPE["marketplace_id"])
    backend = CapabilitiesBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    write_capability = next(item for item in response.json()["items"] if item["id"] == "amazon:listings-write")
    assert write_capability["blockers"] == ["sp_api_context_mismatch"]


def test_capabilities_matrix_uses_resolved_vault_environment(monkeypatch):
    env = {
        "AMAZON_SP_API_CLIENT_ID": "id",
        "AMAZON_SP_API_CLIENT_SECRET": "secret",
        "AMAZON_SP_API_REFRESH_TOKEN": "refresh",
        "AMAZON_SP_API_SELLER_ID": SCOPE["account_id"],
        "AMAZON_MARKETPLACE_ID": SCOPE["marketplace_id"],
        "AMAZON_SP_API_WRITE_ENABLED": "true",
        "AMAZON_SP_API_AWS_ACCESS_KEY": "akid",
        "AMAZON_SP_API_AWS_SECRET_KEY": "secret-key",
    }
    monkeypatch.setattr(WorkerPlatform, "_amazon_runtime_env", staticmethod(lambda: env))
    platform = WorkerPlatform(CapabilitiesBackend())
    result = platform.integration_capabilities_matrix(type("Ctx", (), SCOPE)())
    write_capability = next(item for item in result["items"] if item["id"] == "amazon:listings-write")
    assert result["coverage"] == "configured"
    assert write_capability["write_mode"] == "controlled"


def test_capabilities_exposes_controlled_ads_write_gate(monkeypatch):
    headers = _auth(monkeypatch)
    _amazon_env(monkeypatch)
    for key, value in {
        "AMAZON_ADS_CLIENT_ID": "client",
        "AMAZON_ADS_CLIENT_SECRET": "secret",
        "AMAZON_ADS_REFRESH_TOKEN": "refresh",
        "AMAZON_ADS_PROFILE_ID": "profile",
        "AMAZON_ADS_WRITE_ENABLED": "true",
    }.items():
        monkeypatch.setenv(key, value)
    backend = CapabilitiesBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities", params=SCOPE, headers=headers)
    assert response.status_code == 200, response.text
    ads = next(item for item in response.json()["items"] if item["id"] == "amazon:ads-api")
    assert ads["configured"] is True
    assert ads["write_mode"] == "controlled"
    assert ads["constraints"]["requires_execute_external"] is True


def test_capabilities_denies_foreign_context_before_audit(monkeypatch):
    headers = _auth(monkeypatch)
    _amazon_env(monkeypatch)
    backend = CapabilitiesBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities",
                              params={**SCOPE, "account_id": "foreign-account"}, headers=headers)
    assert response.status_code == 403
    assert backend.audit == []


def test_capabilities_marks_unknown_marketplace_unavailable(monkeypatch):
    headers = _auth(monkeypatch)
    _amazon_env(monkeypatch, marketplace_id="unknown-market")
    backend = CapabilitiesBackend()
    unknown_scope = {**SCOPE, "marketplace_id": "unknown-market"}
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", "unknown-market")
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.get("/api/integrations/capabilities", params=unknown_scope, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["coverage"] == "unavailable"
    assert response.json()["items"][0]["read_mode"] == "unavailable"
