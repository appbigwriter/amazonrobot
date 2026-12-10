from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {"operation_id": "verify-op", "account_id": "verify-account", "marketplace_id": "A2Q3Y263D00KWC"}


class Backend:
    def __init__(self): self.audit = []
    def append_audit(self, _context, **kwargs): self.audit.append(kwargs)
    def health(self): return True


def auth(monkeypatch):
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "verify-token")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", SCOPE["marketplace_id"])
    return {"Authorization": "Bearer verify-token"}


def amazon_env(monkeypatch):
    for key, value in {
        "AMAZON_SP_API_CLIENT_ID": "id", "AMAZON_SP_API_CLIENT_SECRET": "secret",
        "AMAZON_SP_API_REFRESH_TOKEN": "refresh", "AMAZON_SP_API_SELLER_ID": SCOPE["account_id"],
        "AMAZON_MARKETPLACE_ID": SCOPE["marketplace_id"],
    }.items(): monkeypatch.setenv(key, value)


def test_verify_integration_runs_bounded_read_only_probe(monkeypatch):
    auth_headers = auth(monkeypatch); amazon_env(monkeypatch)

    class FakeClient:
        def __init__(self, _settings): pass
        def search_listings(self): return {"items": [{"sku": "SKU-1"}], "pagination": {}}
        def close(self): pass

    monkeypatch.setattr("team_amazon.api_service.AmazonReadClient", FakeClient)
    backend = Backend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/integrations/verify", json={"context": SCOPE}, headers=auth_headers)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "verified"
    assert response.json()["items_seen"] == 1
    assert response.json()["external_mutation"] is False
    assert backend.audit[-1]["action"] == "integration:verify"


def test_verify_catalog_provider_uses_persisted_asin_and_never_mutates(monkeypatch):
    auth_headers = auth(monkeypatch); amazon_env(monkeypatch)

    class Platform(WorkerPlatform):
        def list_products(self, _context): return [{"asin": "B000123456"}]

    class FakeCatalog:
        def __init__(self, _vault): pass
        def fetch_catalog_item(self, *, asin, marketplace_id):
            assert asin == "B000123456" and marketplace_id == SCOPE["marketplace_id"]
            return {"status": "observed", "external_mutation": False}

    monkeypatch.setattr("team_amazon.api_service.SpApiCatalogPricingClient", FakeCatalog)
    backend = Backend()
    with TestClient(create_app(Platform(backend))) as client:
        response = client.post("/api/integrations/verify", json={"context": SCOPE, "provider": "amazon_sp_api_catalog"}, headers=auth_headers)
    assert response.status_code == 200, response.text
    assert response.json() == {"status": "verified", "provider": "amazon_sp_api_catalog", "error_code": None, "http_status": None, "items_seen": 1, "external_mutation": False}


def test_verify_reports_400_without_type_returns_safe_configuration_hint(monkeypatch):
    auth_headers = auth(monkeypatch); amazon_env(monkeypatch)
    monkeypatch.delenv("AMAZON_SP_API_REPORT_TYPE", raising=False)

    class FakeReports:
        def __init__(self, _vault): pass
        def fetch_latest_report_rows(self, *, marketplace_id, report_type):
            assert marketplace_id == SCOPE["marketplace_id"] and report_type is None
            return {"status": "amazon_request_failed", "provider_status": 400, "items": []}

    monkeypatch.setattr("team_amazon.api_service.SpApiReportsClient", FakeReports)
    backend = Backend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/integrations/verify", json={"context": SCOPE, "provider": "amazon_sp_api_reports"}, headers=auth_headers)
    assert response.status_code == 200, response.text
    assert response.json()["resolution_hint"] == {
        "code": "report_type_required",
        "required_env": "AMAZON_SP_API_REPORT_TYPE",
        "next_action": "Configure a permitted SP-API report type before retrying Reports verification.",
    }


def test_verify_ads_provider_reports_missing_credentials_without_mutation(monkeypatch):
    auth_headers = auth(monkeypatch); amazon_env(monkeypatch)

    class FakeAds:
        def __init__(self, _vault): pass
        def fetch_campaigns(self, *, marketplace_id):
            assert marketplace_id == SCOPE["marketplace_id"]
            return {"status": "ads_credentials_missing", "external_mutation": False}

    monkeypatch.setattr("team_amazon.api_service.AmazonAdsApiClient", FakeAds)
    backend = Backend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/integrations/verify", json={"context": SCOPE, "provider": "amazon_ads_api"}, headers=auth_headers)
    assert response.status_code == 200, response.text
    assert response.json() == {"status": "failed", "provider": "amazon_ads_api", "error_code": "ads_credentials_missing", "http_status": None, "items_seen": 0, "external_mutation": False}


def test_verify_persists_redacted_evidence_when_backend_supports_it(monkeypatch):
    auth_headers = auth(monkeypatch); amazon_env(monkeypatch)

    class EvidenceBackend(Backend):
        def create_evidence(self, _context, **kwargs):
            return {"id": "ev-verify", **kwargs}

    class FakeClient:
        def __init__(self, _settings): pass
        def search_listings(self): return {"items": [], "pagination": {}}
        def close(self): pass

    monkeypatch.setattr("team_amazon.api_service.AmazonReadClient", FakeClient)
    backend = EvidenceBackend()
    with TestClient(create_app(WorkerPlatform(backend))) as client:
        response = client.post("/api/integrations/verify", json={"context": SCOPE}, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["evidence_id"] == "ev-verify"
    assert backend.audit[-1]["metadata"]["evidence_id"] == "ev-verify"

