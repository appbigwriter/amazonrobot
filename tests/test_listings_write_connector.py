import json

from team_amazon import connectors
from team_amazon.amazon_read import AmazonReadError
from team_amazon.connectors import AmazonAdsApiClient, SpApiCatalogPricingClient, SpApiListingsWriteClient, SecretVaultProvider


class FakeClient:
    def __init__(self):
        self.calls = []

    def request_json(self, method, path, *, params, payload, allow_mutation):
        self.calls.append((method, path, params, payload, allow_mutation))
        return {"submissionId": "submission-1"}


def test_sp_api_write_uses_official_patch_endpoint_and_explicit_gate(monkeypatch):
    env = {
        "AMAZON_SP_API_WRITE_ENABLED": "true",
        "AMAZON_SP_API_CLIENT_ID": "id",
        "AMAZON_SP_API_CLIENT_SECRET": "secret",
        "AMAZON_SP_API_REFRESH_TOKEN": "refresh",
        "AMAZON_SP_API_SELLER_ID": "seller",
        "AMAZON_MARKETPLACE_ID": "market",
    }
    fake = FakeClient()
    connector = SpApiListingsWriteClient(SecretVaultProvider(env))
    connector._sp_api = lambda: fake
    result = connector.submit_listing_patch(
        seller_id="seller", marketplace_id="market", sku="sku / 1",
        payload={"productType": "PRODUCT", "patches": []}, authorized_reference="approval-1",
    )
    assert result["status"] == "submitted"
    assert fake.calls[0][0] == "PATCH"
    assert fake.calls[0][1] == "/listings/2020-09-01/items/seller/sku%20%2F%201"
    assert fake.calls[0][4] is True


def test_catalog_connector_uses_official_catalog_items_endpoint(monkeypatch):
    env = {"AMAZON_SP_API_CATALOG_ENABLED": "true"}
    class CatalogFake:
        def __init__(self): self.calls = []
        def request_json(self, method, path, *, params=None):
            self.calls.append((method, path, params))
            return {"asin": "B0/ASIN"}
    fake = CatalogFake()
    connector = SpApiCatalogPricingClient(SecretVaultProvider(env))
    connector._sp_api = lambda: fake
    result = connector.fetch_catalog_item(asin="B0/ASIN", marketplace_id="market")
    assert result["status"] == "observed"
    assert fake.calls[0][1] == "/catalog/2022-04-01/items/B0%2FASIN"


def test_combined_catalog_pricing_gate_enables_pricing_connector():
    env = {"AMAZON_SP_API_CATALOG_PRICING_ENABLED": "true"}
    class PricingFake:
        def request_json(self, method, path, *, params=None):
            assert method == "GET"
            assert path == "/products/pricing/v0/items/B000123456"
            return {"offers": []}
    connector = SpApiCatalogPricingClient(SecretVaultProvider(env))
    connector._sp_api = lambda: PricingFake()
    result = connector.fetch_competitive_pricing(asin="B000123456", marketplace_id="market")
    assert result["status"] == "observed"


def test_pricing_forbidden_response_exposes_safe_role_remediation_hint():
    env = {"AMAZON_SP_API_PRICING_ENABLED": "true"}

    class PricingForbidden:
        def request_json(self, method, path, *, params=None):
            raise AmazonReadError("amazon_access_denied", 403)

    connector = SpApiCatalogPricingClient(SecretVaultProvider(env))
    connector._sp_api = lambda: PricingForbidden()
    result = connector.fetch_competitive_pricing(asin="B000123456", marketplace_id="market")
    assert result["status"] == "amazon_access_denied"
    assert result["provider_status"] == 403
    assert result["resolution_hint"] == {
        "code": "amazon_role_or_scope_required",
        "provider": "amazon_sp_api_pricing",
        "required_roles": ["Pricing"],
        "next_action": "Review the SP-API app role, seller authorization, and marketplace scope before retrying.",
    }


def test_sp_api_client_resolves_credentials_from_vault_provider():
    values = {
        "AMAZON_SP_API_CLIENT_ID": "id",
        "AMAZON_SP_API_CLIENT_SECRET": "secret",
        "AMAZON_SP_API_REFRESH_TOKEN": "refresh",
        "AMAZON_SP_API_SELLER_ID": "seller",
        "AMAZON_MARKETPLACE_ID": "market",
        "AMAZON_SP_API_AWS_ACCESS_KEY": "akid",
        "AMAZON_SP_API_AWS_SECRET_KEY": "secret-key",
    }

    class Vault(SecretVaultProvider):
        def __init__(self):
            super().__init__({"TEAM_AMAZON_SECRET_PROVIDER": "vault"})

        def resolve(self, key):
            return values.get(key, "")

    connector = SpApiListingsWriteClient(Vault())
    client = connector._sp_api()
    assert client is not None
    assert client.settings.seller_id == "seller"
    assert client.settings.aws_access_key == "akid"
    client.close()


def test_http_vault_provider_accepts_vault_kv_v2_shape(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return b'{"data":{"data":{"OPENAI_API_KEY":"vault-key"}}}'

    monkeypatch.setattr(connectors.urllib.request, "urlopen", lambda *_args, **_kwargs: Response())
    provider = SecretVaultProvider({
        "TEAM_AMAZON_SECRET_PROVIDER": "vault",
        "TEAM_AMAZON_VAULT_URL": "https://vault.example.test/v1/secret",
        "TEAM_AMAZON_VAULT_TOKEN": "token",
    })
    assert provider.resolve("OPENAI_API_KEY") == "vault-key"


def test_ads_budget_write_requires_policy_and_uses_sp_v3_contract(monkeypatch):
    env = {
        "AMAZON_ADS_WRITE_ENABLED": "true",
        "AMAZON_ADS_CLIENT_ID": "client",
        "AMAZON_ADS_CLIENT_SECRET": "secret",
        "AMAZON_ADS_REFRESH_TOKEN": "refresh",
        "AMAZON_ADS_PROFILE_ID": "profile",
        "AMAZON_ADS_ENDPOINT": "https://ads.example.test",
    }
    connector = AmazonAdsApiClient(SecretVaultProvider(env))
    connector._access_token = lambda: "access-token"
    seen = {}

    class Response:
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return b'{"requestId":"req-1"}'

    def fake_urlopen(request, timeout):
        seen["request"] = request
        seen["timeout"] = timeout
        return Response()

    monkeypatch.setattr(connectors.urllib.request, "urlopen", fake_urlopen)
    result = connector.update_campaign_budget(campaign_id="camp-1", daily_budget="12.50", authorization_ref="approval-1")
    assert result["status"] == "submitted"
    assert result["external_mutation"] is True
    request = seen["request"]
    assert request.get_method() == "PUT"
    assert request.full_url == "https://ads.example.test/sp/campaigns"
    assert request.get_header("Content-type") == "application/vnd.spCampaign.v3+json"
    assert json.loads(request.data) == {"campaigns": [{"campaignId": "camp-1", "budget": {"budget": 12.5, "budgetType": "DAILY"}}]}


def test_ads_budget_write_is_fail_closed_without_policy():
    connector = AmazonAdsApiClient(SecretVaultProvider({
        "AMAZON_ADS_CLIENT_ID": "client", "AMAZON_ADS_CLIENT_SECRET": "secret",
        "AMAZON_ADS_REFRESH_TOKEN": "refresh", "AMAZON_ADS_PROFILE_ID": "profile",
    }))
    result = connector.update_campaign_budget(campaign_id="camp-1", daily_budget="12.50", authorization_ref="approval-1")
    assert result["status"] == "ads_write_disabled_by_policy"
    assert result["external_mutation"] is False

