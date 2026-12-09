from __future__ import annotations

from types import SimpleNamespace

import pytest

import team_amazon.api_service as service
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError


CONTEXT = SimpleNamespace(
    operation_id="category-requirements-service-op",
    account_id="seller",
    marketplace_id="A2Q3Y263D00KWC",
    currency="USD",
)


class CategoryBackend:
    def create_evidence(self, _context, **kwargs):
        return {"id": "ev-category", **kwargs}

    def list_proposals(self, _context):
        return []


class CategoryReader:
    def __init__(self, _settings):
        pass

    def get_listing(self, sku):
        assert sku == "SKU-1"
        return {
            "sku": sku,
            "summaries": [{"marketplaceId": "A2Q3Y263D00KWC", "productType": "SHIRT"}],
            "attributes": {"brand": "   ", "bullet_point": "Valid", "count": 0},
        }

    def close(self):
        pass


class InvalidProductTypeReader(CategoryReader):
    def get_listing(self, sku):
        listing = super().get_listing(sku)
        listing["summaries"][0]["productType"] = "   "
        return listing


class WrongSkuReader(CategoryReader):
    def get_listing(self, sku):
        listing = super().get_listing(sku)
        listing["sku"] = "SKU-OTHER"
        return listing


class MalformedAttributesReader(CategoryReader):
    def get_listing(self, sku):
        listing = super().get_listing(sku)
        listing["attributes"] = ["not", "an", "object"]
        return listing


def configure(monkeypatch):
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_SP_API_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AMAZON_SP_API_REFRESH_TOKEN", "refresh")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", "seller")
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", "A2Q3Y263D00KWC")
    monkeypatch.setenv("AMAZON_SP_API_ENDPOINT", "https://sellingpartnerapi-na.amazon.com")
    monkeypatch.setattr(service, "AmazonReadClient", CategoryReader)
    monkeypatch.setattr(service, "get_product_type_definition", lambda *args, **kwargs: {
        "required_fields": ["brand", "bullet_point", "count"], "schema_version": "v-1",
    })


def test_category_requirements_treats_blank_text_as_missing_but_keeps_zero(monkeypatch):
    configure(monkeypatch)
    platform = WorkerPlatform(CategoryBackend())
    platform.get_product = lambda _context, _product_id: {"id": "p-1", "sku": "SKU-1"}

    result = platform.category_requirements(CONTEXT, "p-1")

    assert result["missing_fields"] == ["brand"]
    assert result["required_fields"] == ["brand", "bullet_point", "count"]


def test_category_requirements_rejects_blank_product_type_before_schema_lookup(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", InvalidProductTypeReader)
    platform = WorkerPlatform(CategoryBackend())
    platform.get_product = lambda _context, _product_id: {"id": "p-1", "sku": "SKU-1"}

    with pytest.raises(DomainError) as error:
        platform.category_requirements(CONTEXT, "p-1")

    assert error.value.code == "product_type_missing"


def test_category_requirements_rejects_unsupported_marketplace_as_domain_error(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", "unsupported-market")
    unsupported = SimpleNamespace(**{**CONTEXT.__dict__, "marketplace_id": "unsupported-market"})
    platform = WorkerPlatform(CategoryBackend())
    platform.get_product = lambda _context, _product_id: {"id": "p-1", "sku": "SKU-1"}

    with pytest.raises(DomainError) as error:
        platform.category_requirements(unsupported, "p-1")

    assert error.value.code == "unsupported_marketplace"


def test_listing_draft_rejects_unsupported_marketplace_before_generation(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", "unsupported-market")
    unsupported = SimpleNamespace(**{**CONTEXT.__dict__, "marketplace_id": "unsupported-market"})
    platform = WorkerPlatform(CategoryBackend())
    platform.get_product = lambda _context, _product_id: {"id": "p-1", "name": "Product"}

    with pytest.raises(DomainError) as error:
        platform.listing_draft(unsupported, "p-1", "draft-key")

    assert error.value.code == "unsupported_marketplace"


def test_category_requirements_rejects_listing_for_different_sku(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", WrongSkuReader)
    platform = WorkerPlatform(CategoryBackend())
    platform.get_product = lambda _context, _product_id: {"id": "p-1", "sku": "SKU-1"}

    with pytest.raises(DomainError) as error:
        platform.category_requirements(CONTEXT, "p-1")

    assert error.value.code == "amazon_listing_identity_mismatch"


def test_category_requirements_rejects_malformed_attributes_before_schema_lookup(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(service, "AmazonReadClient", MalformedAttributesReader)
    schema_calls = []
    monkeypatch.setattr(service, "get_product_type_definition",
                        lambda *args, **kwargs: schema_calls.append(True))
    platform = WorkerPlatform(CategoryBackend())
    platform.get_product = lambda _context, _product_id: {"id": "p-1", "sku": "SKU-1"}

    with pytest.raises(DomainError) as error:
        platform.category_requirements(CONTEXT, "p-1")

    assert error.value.code == "amazon_listing_invalid_attributes"
    assert schema_calls == []
