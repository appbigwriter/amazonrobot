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

