"""Small, explicit marketplace metadata registry.

The IDs and default currency/language values come from Amazon's marketplace
IDs and Sellers API models. Time zones are operational defaults because the
SP-API metadata does not define a single reporting timezone for a marketplace.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, asdict
from typing import Any, Mapping


SOURCE_MARKETPLACE_IDS = "https://developer-docs.amazon.com/sp-api/docs/marketplace-ids"
SOURCE_SELLERS_MODEL = "https://github.com/amzn/selling-partner-api-models/blob/main/models/sellers-api-model/sellers.json"


@dataclass(frozen=True)
class MarketplaceMetadata:
    marketplace_id: str
    name: str
    country_code: str
    currency: str
    language: str
    timezone: str
    sp_api_region: str = "NA"
    aws_region: str = "us-east-1"
    timezone_source: str = "operational_default"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def __getitem__(self, key: str) -> Any:
        return self.to_dict()[key]


_MARKETPLACES: dict[str, MarketplaceMetadata] = {
    "ATVPDKIKX0DER": MarketplaceMetadata(
        "ATVPDKIKX0DER", "Amazon.com", "US", "USD", "en_US", "America/Los_Angeles"
    ),
    "A2Q3Y263D00KWC": MarketplaceMetadata(
        "A2Q3Y263D00KWC", "Amazon.com.br", "BR", "BRL", "pt_BR", "America/Sao_Paulo"
    ),
}


class UnknownMarketplace(ValueError):
    pass


def marketplace_defaults(marketplace_id: str | None = None) -> MarketplaceMetadata:
    """Return immutable defaults for a supported marketplace.

    When omitted, ``AMAZON_MARKETPLACE_ID`` is consulted server-side. Unknown
    IDs fail closed instead of silently inheriting USD/UTC defaults.
    """
    key = (marketplace_id or os.getenv("AMAZON_MARKETPLACE_ID", "")).strip()
    try:
        return _MARKETPLACES[key]
    except KeyError as exc:
        raise UnknownMarketplace("unsupported_marketplace") from exc


def listing_language(marketplace_id: str | None = None, *, override: str | None = None,
                     environ: Mapping[str, str] | None = None) -> str:
    """Resolve listing locale with explicit override before marketplace default."""
    env = environ if environ is not None else os.environ
    if override and override.strip():
        return override.strip()
    metadata = marketplace_defaults(marketplace_id)
    scoped_key = f"AMAZON_{metadata.country_code}_LISTING_LANGUAGE"
    return (env.get(scoped_key) or env.get("AMAZON_LISTING_LANGUAGE") or metadata.language).strip()


__all__ = ["MarketplaceMetadata", "UnknownMarketplace", "marketplace_defaults", "listing_language"]
