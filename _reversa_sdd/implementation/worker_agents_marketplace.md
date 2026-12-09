# Marketplace metadata and recommendation hardening

## Marketplace registry

`src/team_amazon/marketplace.py` supports the US (`ATVPDKIKX0DER`) and Brazil (`A2Q3Y263D00KWC`) marketplace IDs, with names, default currency, default listing locale, SP-API region and operational timezone. IDs follow Amazon's [Marketplace IDs documentation](https://developer-docs.amazon.com/sp-api/docs/marketplace-ids); US currency/locale fields are aligned with the official [Sellers API model](https://github.com/amzn/selling-partner-api-models/blob/main/models/sellers-api-model/sellers.json). Timezones are explicitly marked `operational_default`, not claimed as SP-API reporting metadata.

`marketplace_defaults` fails closed for unknown IDs. `listing_language` supports explicit argument override, scoped environment override, then marketplace default.

## Recommendation safety

`recommendations.py` now rejects string, boolean, NaN and infinity numeric facts as evidence gaps. Invalid `buyable`, `listing_complete`, aptitude, capacity and personalization values remain pending rather than becoming eligible.

Evidence: `tests/test_marketplace.py` (4 tests) and `tests/test_recommendations.py` (6 tests). No external calls or mutations.

