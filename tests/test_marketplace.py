import pytest

from team_amazon.marketplace import UnknownMarketplace, listing_language, marketplace_defaults


def test_supported_marketplace_defaults():
    us = marketplace_defaults("ATVPDKIKX0DER")
    br = marketplace_defaults("A2Q3Y263D00KWC")
    assert (us.name, us.currency, us.language, us.country_code) == ("Amazon.com", "USD", "en_US", "US")
    assert (br.name, br.currency, br.language, br.country_code) == ("Amazon.com.br", "BRL", "pt_BR", "BR")
    assert br["timezone"] == "America/Sao_Paulo"


def test_unknown_marketplace_fails_closed():
    with pytest.raises(UnknownMarketplace):
        marketplace_defaults("unknown")


def test_listing_language_override_precedence():
    assert listing_language("A2Q3Y263D00KWC") == "pt_BR"
    assert listing_language("A2Q3Y263D00KWC", override="en_US") == "en_US"
    assert listing_language("A2Q3Y263D00KWC", environ={"AMAZON_BR_LISTING_LANGUAGE": "es_MX"}) == "es_MX"

