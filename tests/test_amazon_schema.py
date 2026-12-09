import httpx
import pytest

from team_amazon.amazon_read import AmazonSettings
from team_amazon.amazon_schema import (
    MAX_SCHEMA_DOCUMENT_BYTES,
    AmazonSchemaError,
    get_product_type_definition,
)


def settings():
    return AmazonSettings("id", "secret", "refresh", "seller", "market")


def definition(resource="https://schema.s3.amazonaws.com/product.json?X-Amz-Signature=secret"):
    return {
        "schema": {"link": {"resource": resource, "verb": "GET"}},
        "requirements": "LISTING",
        "requirementsEnforced": "ENFORCED",
        "locale": "en_US",
        "marketplaceIds": ["market"],
        "productType": "SHIRT",
        "productTypeVersion": {"version": "v-1", "latest": True},
    }


def test_definition_download_is_read_only_and_does_not_forward_oauth():
    calls = []

    def handle(request):
        calls.append(request)
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        if request.url.path.startswith("/definitions/"):
            assert request.headers["x-amz-access-token"] == "token"
            assert request.headers.get("authorization") is None
            assert request.headers.get("cookie") is None
            assert request.headers.get("proxy-authorization") is None
            assert request.url.params["sellerId"] == "seller"
            assert request.url.params["marketplaceIds"] == "market"
            assert request.url.params["productTypeVersion"] == "LATEST"
            assert request.url.params["requirementsEnforced"] == "ENFORCED"
            return httpx.Response(200, json=definition())
        assert request.headers.get("x-amz-access-token") is None
        assert request.headers.get("authorization") is None
        assert request.headers.get("cookie") is None
        assert request.headers.get("proxy-authorization") is None
        assert request.url.host == "schema.s3.amazonaws.com"
        return httpx.Response(200, json={"$schema": "meta", "required": ["item_name", "brand"]})

    client = httpx.Client(
        transport=httpx.MockTransport(handle),
        follow_redirects=True,
        headers={
            "Authorization": "Bearer default-credential",
            "Cookie": "session=private",
            "x-amz-access-token": "default-token",
        },
        auth=("default-user", "default-password"),
    )
    result = get_product_type_definition(
        settings(), "SHIRT", locale="en_US", client=client
    )
    assert result["required_fields"] == ["item_name", "brand"]
    assert result["schema_version"] == "v-1"
    assert result["source"]["marketplace_id"] == "market"
    assert "?" not in result["source"]["schema_url"]
    assert len(calls) == 3


def test_oversized_schema_document_is_rejected_without_unbounded_parse():
    def handle(request):
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        if request.url.path.startswith("/definitions/"):
            return httpx.Response(200, json=definition())
        return httpx.Response(200, content=b"x" * (MAX_SCHEMA_DOCUMENT_BYTES + 1))

    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError, match="document_too_large"):
        get_product_type_definition(settings(), "SHIRT", client=client)


@pytest.mark.parametrize("required", [[""], [" field"], ["field", "field"], ["f" * 201], "field"])
def test_invalid_required_fields_are_rejected(required):
    def handle(request):
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        if request.url.path.startswith("/definitions/"):
            return httpx.Response(200, json=definition())
        return httpx.Response(200, json={"$schema": "meta", "required": required})

    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError, match="invalid_document"):
        get_product_type_definition(settings(), "SHIRT", client=client)


def test_blank_product_type_version_is_rejected_before_document_download():
    calls = []

    def handle(request):
        calls.append(request)
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        if request.url.path.startswith("/definitions/"):
            return httpx.Response(200, json={**definition(), "productTypeVersion": {"version": " "}})
        pytest.fail("schema document should not be downloaded")

    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError, match="invalid_definition"):
        get_product_type_definition(settings(), "SHIRT", client=client)
    assert len(calls) == 2


def test_definition_forbidden_is_explicit_missing_access():
    def handle(request):
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        return httpx.Response(403, json={"message": "credential details"})

    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError) as error:
        get_product_type_definition(settings(), "SHIRT", client=client)
    assert error.value.code == "amazon_schema_missing_access"
    assert error.value.status == 403
    assert "credential" not in str(error.value)


def test_unsafe_schema_document_url_is_rejected_before_download():
    calls = []

    def handle(request):
        calls.append(request)
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        return httpx.Response(200, json=definition("https://evil.example/schema.json"))

    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError, match="unsafe_document_url"):
        get_product_type_definition(settings(), "SHIRT", client=client)
    assert len(calls) == 2


@pytest.mark.parametrize("resource", ["https://schema.s3.amazonaws.com", "https://schema.s3.amazonaws.com/"])
def test_schema_document_url_requires_object_path(resource):
    calls = []

    def handle(request):
        calls.append(request)
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        return httpx.Response(200, json=definition(resource))

    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError, match="unsafe_document_url"):
        get_product_type_definition(settings(), "SHIRT", client=client)
    assert len(calls) == 2


@pytest.mark.parametrize("verb", ["POST", "DELETE", 1])
def test_unsafe_schema_document_method_is_rejected_before_download(verb):
    calls = []

    def handle(request):
        calls.append(request)
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        return httpx.Response(200, json={
            **definition(), "schema": {"link": {"resource": "https://schema.s3.amazonaws.com/product.json", "verb": verb}},
        })

    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError, match="unsafe_document_method"):
        get_product_type_definition(settings(), "SHIRT", client=client)
    assert len(calls) == 2


def test_invalid_product_type_fails_before_network():
    client = httpx.Client(transport=httpx.MockTransport(lambda request: pytest.fail("network call")))
    with pytest.raises(AmazonSchemaError, match="invalid_product_type"):
        get_product_type_definition(settings(), "  ", client=client)


@pytest.mark.parametrize("kwargs,code", [
    ({"locale": 1}, "invalid_locale"),
    ({"locale": "   "}, "invalid_locale"),
    ({"parentage_level": "p" * 101}, "invalid_parentage_level"),
])
def test_definition_rejects_invalid_query_parameters_before_network(kwargs, code):
    client = httpx.Client(transport=httpx.MockTransport(lambda request: pytest.fail("network call")))
    with pytest.raises(AmazonSchemaError, match=code):
        get_product_type_definition(settings(), "SHIRT", client=client, **kwargs)


@pytest.mark.parametrize("marketplaces", [["market", 1], ["market", " "], ["market", "market"], "market", ["other"]])
def test_definition_rejects_malformed_or_foreign_marketplace_list(marketplaces):
    def handle(request):
        if request.url.host == "api.amazon.com":
            return httpx.Response(200, json={"access_token": "token", "expires_in": 3600})
        return httpx.Response(200, json={**definition(), "marketplaceIds": marketplaces})
    client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(AmazonSchemaError) as error:
        get_product_type_definition(settings(), "SHIRT", client=client)
    assert error.value.code in {"amazon_schema_invalid_definition", "amazon_schema_marketplace_mismatch"}
