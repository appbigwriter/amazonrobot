from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {
    "operation_id": "catalog-sync-op",
    "account_id": "seller-catalog-sync",
    "marketplace_id": "ATVPDKIKX0DER",
}


class FakeDb:
    def __init__(self):
        self.evidence = []
        self.snapshots = []
        self.audit = []

    def health(self):
        return True

    def create_evidence(self, context, **kwargs):
        row = {"id": f"ev-{len(self.evidence) + 1}", **kwargs}
        self.evidence.append(row)
        return row

    def persist_external_snapshot(self, context, **kwargs):
        row = {"id": f"snap-{len(self.snapshots) + 1}", **kwargs}
        self.snapshots.append(row)
        return row

    def append_audit(self, context, **kwargs):
        self.audit.append(kwargs)


class FakeCatalogPricingClient:
    def __init__(self, _vault):
        pass

    def fetch_catalog_item(self, *, asin, marketplace_id):
        return {"status": "observed", "external_mutation": False,
                "asin": asin, "marketplace_id": marketplace_id,
                "payload": {"asin": asin, "title": "Observed product"}}

    def fetch_competitive_pricing(self, *, asin, marketplace_id):
        return {"status": "observed", "external_mutation": False,
                "asin": asin, "marketplace_id": marketplace_id,
                "payload": {"offers": [{"price": "19.90"}]}}


def test_catalog_pricing_sync_is_contextual_read_only_and_persisted(monkeypatch):
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "catalog-reader")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", SCOPE["marketplace_id"])
    monkeypatch.setattr("team_amazon.api_service.SpApiCatalogPricingClient", FakeCatalogPricingClient)
    db = FakeDb()
    client = TestClient(create_app(WorkerPlatform(db)))

    response = client.post("/api/catalog-pricing/sync", json={"context": SCOPE, "asin": "B000123456"},
                           headers={"Authorization": "Bearer catalog-reader"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "observed"
    assert body["external_mutation"] is False
    assert body["observations"]["catalog"]["payload"]["asin"] == "B000123456"
    assert body["evidence_id"] == "ev-1"
    assert body["snapshot_id"] == "snap-1"
    assert db.snapshots[0]["provider"] == "amazon_sp_api_catalog_pricing"
    assert db.audit[0]["action"] == "sync:catalog-pricing"


def test_catalog_pricing_sync_rejects_empty_source_selection(monkeypatch):
    monkeypatch.setenv("AUTHORITY_READER_TOKEN", "catalog-reader")
    monkeypatch.setenv("AUTHORITY_READER_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_READER_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_READER_MARKETPLACES", SCOPE["marketplace_id"])
    db = FakeDb()
    client = TestClient(create_app(WorkerPlatform(db)))

    response = client.post("/api/catalog-pricing/sync", json={"context": SCOPE, "asin": "B000123456",
                                                               "include_catalog": False,
                                                               "include_pricing": False},
                           headers={"Authorization": "Bearer catalog-reader"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "sync_sources_required"
