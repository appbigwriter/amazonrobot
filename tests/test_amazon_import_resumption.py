from __future__ import annotations

from types import SimpleNamespace

import pytest

import team_amazon.api_service as service
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError


CONTEXT = SimpleNamespace(operation_id="import-resume-op", account_id="seller", marketplace_id="A2Q3Y263D00KWC", currency="USD")


class ImportRepository:
    def __init__(self, *, fail_create=False, existing_products=None):
        self.checkpoint = None
        self.saved = []
        self.fail_create = fail_create
        self.evidence = None
        self.existing_products = list(existing_products or [])

    def get_checkpoint(self, _context, _provider):
        return self.checkpoint

    def save_checkpoint(self, _context, _provider, **values):
        self.checkpoint = dict(values)
        self.saved.append(dict(values))
        return self.checkpoint

    def list_products(self, _context, include_archived=False):
        return self.existing_products

    def create_product(self, *_args, **_kwargs):
        if self.fail_create:
            raise DomainError("product_write_failed", "fixture write failed")
        return {"id": "p-1", "sku": "SKU-1", "version": 1}

    def create_evidence(self, _context, **kwargs):
        self.evidence = kwargs
        return {"id": "ev-1", **kwargs}


class AmazonProvider:
    def __init__(self, _settings):
        pass

    def search_listings(self, page_token=None):
        assert page_token is None
        return {"items": [{"sku": "SKU-1", "summaries": [{"marketplaceId": "A2Q3Y263D00KWC", "itemName": "Item"}]}],
                "pagination": {"nextToken": "opaque-page-2"}}

    def close(self):
        pass


class MissingSummaryProvider(AmazonProvider):
    def search_listings(self, page_token=None):
        return {"items": [{"sku": "SKU-1"}], "pagination": {}}


class ConflictingAsinProvider(AmazonProvider):
    def search_listings(self, page_token=None):
        return {"items": [{"sku": "SKU-1", "summaries": [{"marketplaceId": "A2Q3Y263D00KWC", "asin": "ASIN-NEW"}]}],
                "pagination": {}}


class ResumingAmazonProvider(AmazonProvider):
    tokens = []

    def search_listings(self, page_token=None):
        self.tokens.append(page_token)
        assert page_token == "opaque-page-2"
        return {"items": [{"sku": "SKU-2", "summaries": [{"marketplaceId": "A2Q3Y263D00KWC", "itemName": "Resumed"}]}],
                "pagination": {}}


class StalledCursorProvider(AmazonProvider):
    def search_listings(self, page_token=None):
        assert page_token == "opaque-page-2"
        return {"items": [{"sku": "SKU-2", "summaries": [{"marketplaceId": "A2Q3Y263D00KWC", "itemName": "Stalled"}]}],
                "pagination": {"nextToken": "opaque-page-2"}}


class MalformedPageProvider(AmazonProvider):
    def search_listings(self, page_token=None):
        return {"items": {"sku": "SKU-1"}, "pagination": {}}


def configure(monkeypatch):
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AMAZON_SP_API_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", "seller")
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", "A2Q3Y263D00KWC")
    monkeypatch.setenv("AMAZON_SP_API_ENDPOINT", "https://sellingpartnerapi-na.amazon.com")
    monkeypatch.setattr(service, "AmazonReadClient", AmazonProvider)


def test_import_preserves_failed_checkpoint_when_persistence_fails(monkeypatch):
    configure(monkeypatch)
    repository = ImportRepository(fail_create=True)
    with pytest.raises(DomainError, match="fixture write failed"):
        WorkerPlatform(repository).import_amazon(CONTEXT)
    assert repository.checkpoint == {
        "next_token": None, "status": "failed", "items_seen": 0,
        "last_error_code": "product_write_failed",
    }
    assert repository.saved[-1]["status"] == "failed"


def test_import_page_evidence_idempotency_key_hashes_opaque_cursor(monkeypatch):
    configure(monkeypatch)
    repository = ImportRepository()
    result = WorkerPlatform(repository).import_amazon(CONTEXT)
    assert result["status"] == "partial"
    assert repository.evidence is not None
    assert "opaque-page-2" not in repository.evidence["idempotency_key"]
    assert repository.evidence["idempotency_key"].startswith("amazon-import:")


def test_import_preview_reports_conflict_without_persisting(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", ConflictingAsinProvider)
    repository = ImportRepository(existing_products=[
        {"id": "p-1", "sku": "SKU-1", "asin": "ASIN-OLD", "version": 1},
    ])
    result = WorkerPlatform(repository).preview_amazon_import(CONTEXT)
    assert result["status"] == "preview"
    assert result["conflict_count"] == 1
    assert result["conflicts"][0]["sku"] == "SKU-1"
    assert result["external_mutation"] is False
    assert repository.checkpoint is None
    assert repository.evidence is None


def test_import_rejects_listing_without_marketplace_summary(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", MissingSummaryProvider)
    repository = ImportRepository()
    with pytest.raises(DomainError, match="identidade incompatível"):
        WorkerPlatform(repository).import_amazon(CONTEXT)
    assert repository.checkpoint["status"] == "failed"
    assert repository.checkpoint["last_error_code"] == "amazon_identity_mismatch"


def test_import_rejects_conflicting_asin_for_existing_sku(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", ConflictingAsinProvider)
    repository = ImportRepository(existing_products=[
        {"id": "p-1", "sku": "SKU-1", "asin": "ASIN-OLD", "version": 1},
    ])
    with pytest.raises(DomainError, match="ASIN retornado"):
        WorkerPlatform(repository).import_amazon(CONTEXT)
    assert repository.checkpoint["status"] == "failed"
    assert repository.checkpoint["last_error_code"] == "asin_sku_mismatch"


def test_import_rejects_malformed_provider_page_before_persistence(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", MalformedPageProvider)
    repository = ImportRepository()
    with pytest.raises(DomainError) as error:
        WorkerPlatform(repository).import_amazon(CONTEXT)
    assert error.value.code == "amazon_invalid_page"
    assert repository.checkpoint == {
        "next_token": None, "status": "failed", "items_seen": 0,
        "last_error_code": "amazon_invalid_page",
    }


def test_import_resumes_saved_cursor_and_completes_page(monkeypatch):
    configure(monkeypatch)
    ResumingAmazonProvider.tokens = []
    monkeypatch.setattr(service, "AmazonReadClient", ResumingAmazonProvider)
    repository = ImportRepository()
    repository.checkpoint = {
        "next_token": "opaque-page-2", "status": "partial", "items_seen": 20,
        "last_error_code": None,
    }

    result = WorkerPlatform(repository).import_amazon(CONTEXT)

    assert ResumingAmazonProvider.tokens == ["opaque-page-2"]
    assert result["status"] == "completed"
    assert result["imported_count"] == 1
    assert repository.checkpoint["next_token"] is None
    assert repository.checkpoint["items_seen"] == 21


def test_import_rejects_stalled_cursor_and_preserves_checkpoint(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", StalledCursorProvider)
    repository = ImportRepository()
    repository.checkpoint = {
        "next_token": "opaque-page-2", "status": "partial", "items_seen": 20,
        "last_error_code": None,
    }

    with pytest.raises(DomainError) as error:
        WorkerPlatform(repository).import_amazon(CONTEXT)

    assert error.value.code == "amazon_cursor_not_advanced"
    assert repository.checkpoint["status"] == "failed"
    assert repository.checkpoint["next_token"] == "opaque-page-2"
    assert repository.checkpoint["items_seen"] == 20


def test_import_rejects_unsupported_marketplace_before_provider_call(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", "unsupported-market")
    unsupported = SimpleNamespace(**{**CONTEXT.__dict__, "marketplace_id": "unsupported-market"})

    class ShouldNotBeCalled:
        def __init__(self, _settings):
            pytest.fail("provider should not be created")

    monkeypatch.setattr(service, "AmazonReadClient", ShouldNotBeCalled)
    repository = ImportRepository()
    with pytest.raises(DomainError) as error:
        WorkerPlatform(repository).import_amazon(unsupported)
    assert error.value.code == "unsupported_marketplace"
    assert repository.checkpoint is None


def test_import_rejects_non_boolean_restart_before_configuration(monkeypatch):
    repository = ImportRepository()
    with pytest.raises(DomainError) as error:
        WorkerPlatform(repository).import_amazon(CONTEXT, restart="yes")
    assert error.value.code == "restart_invalid"
    assert repository.checkpoint is None

