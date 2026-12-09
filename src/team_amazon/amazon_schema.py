"""Read-only Product Type Definitions adapter.

The SP-API response contains short-lived links to JSON schema documents.  The
definition request carries the seller access token; the document download does
not, because the link is a pre-authorized resource URL.  This module never
publishes or mutates listings.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote, urlsplit, urlunsplit

import httpx

from .amazon_read import AmazonReadClient, AmazonReadError, AmazonSettings


class AmazonSchemaError(AmazonReadError):
    """Stable, sanitized Product Type Definitions error."""

    def __init__(self, code: str, status: int | None = None):
        super().__init__(code, status)


_ALLOWED_DOCUMENT_SUFFIXES = ("amazonaws.com", "amazon.com")
MAX_SCHEMA_DOCUMENT_BYTES = 5 * 1024 * 1024
SCHEMA_DOCUMENT_TIMEOUT_SECONDS = 25.0
_SENSITIVE_DOWNLOAD_HEADERS = {
    "authorization", "proxy-authorization", "cookie", "x-amz-access-token",
    "x-amz-security-token",
}
_SENSITIVE_DEFINITION_HEADERS = {
    "authorization", "proxy-authorization", "cookie", "x-amz-security-token",
}


def _schema_document_url(value: Any) -> str:
    """Validate a schema link before making an unauthenticated GET."""
    if not isinstance(value, str) or len(value) > 4096:
        raise AmazonSchemaError("amazon_schema_unsafe_document_url")
    try:
        parsed = urlsplit(value)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        port = parsed.port
    except ValueError:
        raise AmazonSchemaError("amazon_schema_unsafe_document_url") from None
    if (
        parsed.scheme.lower() != "https"
        or not hostname
        or not parsed.path or parsed.path == "/"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or (port is not None and port != 443)
        or not any(hostname == suffix or hostname.endswith("." + suffix)
                   for suffix in _ALLOWED_DOCUMENT_SUFFIXES)
    ):
        raise AmazonSchemaError("amazon_schema_unsafe_document_url")
    return value


def _public_document_url(value: str) -> str:
    """Keep provenance useful without persisting a signed query string."""
    parsed = urlsplit(value)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def _definition_version(definition: Mapping[str, Any]) -> str | None:
    version = definition.get("productTypeVersion")
    if isinstance(version, Mapping) and isinstance(version.get("version"), str):
        value = version["version"]
        return value if value.strip() else None
    if isinstance(version, str):
        return version if version.strip() else None
    return None


class AmazonSchemaClient:
    """Retrieve and materialize one Product Type Definition schema."""

    def __init__(self, settings: AmazonSettings,
                 client: httpx.Client | None = None,
                 read_client: AmazonReadClient | None = None):
        if read_client is not None and client is not None:
            raise ValueError("provide client or read_client, not both")
        self.reader = read_client or AmazonReadClient(settings, client=client)
        self.settings = self.reader.settings
        self._owns_reader = read_client is None

    def close(self) -> None:
        if self._owns_reader:
            self.reader.close()

    def _definition(self, product_type: str, *, locale: str | None,
                    parentage_level: str | None) -> tuple[dict[str, Any], str]:
        if not isinstance(product_type, str) or not product_type.strip() or len(product_type) > 200:
            raise AmazonSchemaError("amazon_schema_invalid_product_type")
        for value, code in ((locale, "amazon_schema_invalid_locale"),
                            (parentage_level, "amazon_schema_invalid_parentage_level")):
            if value is not None and (not isinstance(value, str) or not value.strip() or len(value) > 100):
                raise AmazonSchemaError(code)
        product_type = product_type.strip()
        params: dict[str, str] = {
            "sellerId": self.settings.seller_id,
            "marketplaceIds": self.settings.marketplace_id,
            "productTypeVersion": "LATEST",
            "requirements": "LISTING",
            "requirementsEnforced": "ENFORCED",
        }
        if locale:
            params["locale"] = locale
        if parentage_level:
            params["parentageLevel"] = parentage_level
        path = "/definitions/2020-09-01/productTypes/" + quote(product_type, safe="")
        try:
            try:
                token = self.reader._access_token()
            except AmazonReadError as exc:
                if exc.status in {401, 403}:
                    raise AmazonSchemaError("amazon_schema_missing_access", exc.status) from None
                raise AmazonSchemaError("amazon_schema_auth_failed", exc.status) from None
            request = self.reader.client.build_request(
                "GET", self.settings.endpoint + path,
                headers={"x-amz-access-token": token, "user-agent": "TeamAmazon/0.1",
                         "accept": "application/json"},
                params=params,
            )
            for header in tuple(request.headers):
                if header.lower() in _SENSITIVE_DEFINITION_HEADERS:
                    del request.headers[header]
            response = self.reader.client.send(request, auth=None, follow_redirects=False)
        except AmazonSchemaError:
            raise
        except httpx.HTTPError:
            raise AmazonSchemaError("amazon_schema_connection_failed") from None
        if response.status_code in {401, 403}:
            raise AmazonSchemaError("amazon_schema_missing_access", response.status_code)
        if response.status_code == 404:
            raise AmazonSchemaError("amazon_schema_not_found", response.status_code)
        if response.status_code == 429:
            raise AmazonSchemaError("amazon_schema_rate_limited", response.status_code)
        if response.status_code != 200:
            raise AmazonSchemaError("amazon_schema_failed", response.status_code)
        try:
            definition = response.json()
        except (TypeError, ValueError):
            raise AmazonSchemaError("amazon_schema_invalid_definition") from None
        if not isinstance(definition, dict):
            raise AmazonSchemaError("amazon_schema_invalid_definition")
        marketplaces = definition.get("marketplaceIds")
        if (not isinstance(marketplaces, list)
                or any(not isinstance(item, str) or not item.strip() for item in marketplaces)
                or len(set(marketplaces)) != len(marketplaces)):
            raise AmazonSchemaError("amazon_schema_invalid_definition")
        if self.settings.marketplace_id not in marketplaces:
            raise AmazonSchemaError("amazon_schema_marketplace_mismatch")
        if definition.get("productType") not in (None, product_type):
            raise AmazonSchemaError("amazon_schema_product_type_mismatch")
        if definition.get("productTypeVersion") is not None and _definition_version(definition) is None:
            raise AmazonSchemaError("amazon_schema_invalid_definition")
        link = definition.get("schema")
        if not isinstance(link, Mapping):
            raise AmazonSchemaError("amazon_schema_missing_document")
        link_data = link.get("link")
        if not isinstance(link_data, Mapping):
            raise AmazonSchemaError("amazon_schema_missing_document")
        if "verb" in link_data and link_data.get("verb") != "GET":
            raise AmazonSchemaError("amazon_schema_unsafe_document_method")
        schema_url = _schema_document_url(link_data.get("resource"))
        return definition, schema_url

    def get_definition(self, product_type: str, *, locale: str | None = None,
                       parentage_level: str | None = None) -> dict[str, Any]:
        """Return schema facts for future validation; never submit listing data."""
        definition, schema_url = self._definition(product_type, locale=locale,
                                                   parentage_level=parentage_level)
        try:
            # build_request merges client defaults, so remove every credential
            # header after building it; send(auth=None) also disables default
            # httpx auth on this pre-authorized, separate document host.
            request = self.reader.client.build_request(
                "GET", schema_url,
                headers={"user-agent": "TeamAmazon/0.1", "accept": "application/json"},
                timeout=SCHEMA_DOCUMENT_TIMEOUT_SECONDS,
            )
            for header in tuple(request.headers):
                if header.lower() in _SENSITIVE_DOWNLOAD_HEADERS:
                    del request.headers[header]
            response = self.reader.client.send(
                request, auth=None, follow_redirects=False, stream=True,
            )
        except httpx.HTTPError:
            raise AmazonSchemaError("amazon_schema_document_connection_failed") from None
        try:
            if response.status_code in {401, 403}:
                raise AmazonSchemaError("amazon_schema_missing_access", response.status_code)
            if response.status_code != 200:
                raise AmazonSchemaError("amazon_schema_document_failed", response.status_code)
            chunks: list[bytes] = []
            size = 0
            try:
                for chunk in response.iter_bytes():
                    size += len(chunk)
                    if size > MAX_SCHEMA_DOCUMENT_BYTES:
                        raise AmazonSchemaError("amazon_schema_document_too_large")
                    chunks.append(chunk)
                schema = httpx.Response(200, content=b"".join(chunks)).json()
            except AmazonSchemaError:
                raise
            except (TypeError, ValueError, httpx.HTTPError):
                raise AmazonSchemaError("amazon_schema_invalid_document") from None
        finally:
            response.close()
        if not isinstance(schema, dict):
            raise AmazonSchemaError("amazon_schema_invalid_document")
        required = schema.get("required", [])
        if (not isinstance(required, list)
                or any(not isinstance(field, str) or field != field.strip() or not field.strip()
                       or len(field) > 200 for field in required)
                or len(set(required)) != len(required)):
            raise AmazonSchemaError("amazon_schema_invalid_document")
        return {
            "required_fields": required,
            "schema_version": _definition_version(definition),
            "source": {
                "product_type": definition.get("productType", product_type),
                "seller_id": self.settings.seller_id,
                "marketplace_id": self.settings.marketplace_id,
                "definition_endpoint": self.settings.endpoint + "/definitions/2020-09-01",
                "schema_url": _public_document_url(schema_url),
                "requirements": definition.get("requirements"),
                "requirements_enforced": definition.get("requirementsEnforced"),
                "locale": definition.get("locale"),
            },
            "schema": schema,
        }


def get_product_type_definition(settings: AmazonSettings, product_type: str, *,
                               locale: str | None = None,
                               parentage_level: str | None = None,
                               client: httpx.Client | None = None,
                               read_client: AmazonReadClient | None = None) -> dict[str, Any]:
    """Convenience one-shot wrapper around :class:`AmazonSchemaClient`."""
    adapter = AmazonSchemaClient(settings, client=client, read_client=read_client)
    try:
        return adapter.get_definition(product_type, locale=locale,
                                      parentage_level=parentage_level)
    finally:
        adapter.close()


fetch_product_type_definition = get_product_type_definition

__all__ = [
    "AmazonSchemaClient", "AmazonSchemaError", "fetch_product_type_definition",
    "get_product_type_definition",
]
