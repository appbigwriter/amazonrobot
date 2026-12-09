from __future__ import annotations

from types import SimpleNamespace

import team_amazon.api_service as service
from team_amazon.api_service import WorkerPlatform


CONTEXT = SimpleNamespace(
    operation_id="category-requirements-service-op",
    account_id="seller",
    marketplace_id="A2Q3Y263D00KWC",
    currency="USD",
)


class CategoryBackend:
    def create_evidence(self, _context, **kwargs):
        return {"id": "ev-category", **kwargs}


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
