from team_amazon.connectors import SpApiListingsWriteClient, SecretVaultProvider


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

