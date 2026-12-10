import httpx

from team_amazon.amazon_read import AmazonReadClient, AmazonReadError, AmazonSettings
from team_amazon.aws_sigv4 import sign_request


def test_sigv4_signs_deterministically_and_includes_access_token():
    request = httpx.Request(
        "GET",
        "https://sellingpartnerapi-na.amazon.com/listings/2021-08-01/items/seller/SKU?marketplaceIds=market",
        headers={"x-amz-access-token": "lwa-token"},
    )
    from datetime import datetime, timezone
    sign_request(request, access_key="AKIAEXAMPLE", secret_key="secret", region="us-east-1",
                 now=datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc))
    assert request.headers["authorization"].startswith("AWS4-HMAC-SHA256 Credential=AKIAEXAMPLE/")
    assert "host" in request.headers["authorization"]
    assert "x-amz-access-token" in request.headers["authorization"]
    assert request.headers["x-amz-date"] == "20261210T120000Z"


def test_read_client_adds_sigv4_only_when_aws_credentials_are_configured():
    seen = []
    def handle(request):
        seen.append(request)
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        return httpx.Response(200, json={"sku": "sku"})

    settings = AmazonSettings("id", "secret", "refresh", "seller", "market",
                              aws_access_key="AKIA", aws_secret_key="SECRET")
    client = AmazonReadClient(settings, httpx.Client(transport=httpx.MockTransport(handle)))
    client.get_listing("sku")
    request = seen[-1]
    assert request.headers["authorization"].startswith("AWS4-HMAC-SHA256")


def test_request_json_blocks_mutation_without_explicit_opt_in():
    client = AmazonReadClient(AmazonSettings("id", "secret", "refresh", "seller", "market"),
                              httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json={}))))
    import pytest
    with pytest.raises(AmazonReadError, match="amazon_mutation_not_allowed"):
        client.request_json("PUT", "/listings/2021-08-01/items/seller/sku", payload={})

