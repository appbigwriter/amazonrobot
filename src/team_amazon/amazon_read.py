"""Amazon Listings Items read-only connector. Credentials never leave the server."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import quote

import httpx

from .aws_sigv4 import sign_request


class AmazonReadError(RuntimeError):
    def __init__(self, code: str, status: int | None = None):
        self.code, self.status = code, status
        super().__init__(code)


_ALLOWED_ENDPOINTS = frozenset({
    'https://sellingpartnerapi-na.amazon.com',
    'https://sellingpartnerapi-eu.amazon.com',
    'https://sellingpartnerapi-fe.amazon.com',
})
_SENSITIVE_CLIENT_HEADERS = frozenset({
    'authorization', 'proxy-authorization', 'cookie', 'x-amz-security-token',
})


def _strip_sensitive_headers(request: httpx.Request, *, keep_access_token: bool = False) -> None:
    for header in tuple(request.headers):
        if (header.lower() in _SENSITIVE_CLIENT_HEADERS
                or (header.lower() == 'x-amz-access-token' and not keep_access_token)):
            del request.headers[header]


def _validate_status(value: Any) -> None:
    if isinstance(value, str):
        if not value.strip():
            raise AmazonReadError('amazon_invalid_status')
        return
    if isinstance(value, list) and value and all(isinstance(status, str) and status.strip() for status in value):
        return
    raise AmazonReadError('amazon_invalid_status')


def _validate_listing_item(item: Any, marketplace_id: str, *, expected_sku: str | None = None) -> dict:
    if (not isinstance(item, dict) or not isinstance(item.get('sku'), str)
            or not item['sku'].strip() or len(item['sku']) > 200):
        raise AmazonReadError('amazon_invalid_listing_shape')
    if expected_sku is not None and item['sku'] != expected_sku:
        raise AmazonReadError('amazon_listing_identity_mismatch')
    if 'status' in item:
        _validate_status(item['status'])
    summaries = item.get('summaries')
    if summaries is not None:
        if not isinstance(summaries, list):
            raise AmazonReadError('amazon_invalid_summary_shape')
        for summary in summaries:
            if not isinstance(summary, dict):
                raise AmazonReadError('amazon_invalid_summary_shape')
            if ('marketplaceId' not in summary
                    or not isinstance(summary['marketplaceId'], str)):
                raise AmazonReadError('amazon_invalid_summary_shape')
            if summary['marketplaceId'] != marketplace_id:
                raise AmazonReadError('amazon_marketplace_mismatch')
            if 'status' in summary:
                _validate_status(summary['status'])
    attributes = item.get('attributes')
    if attributes is not None and not isinstance(attributes, dict):
        raise AmazonReadError('amazon_invalid_attribute_shape')
    issues = item.get('issues')
    if issues is not None:
        if not isinstance(issues, list):
            raise AmazonReadError('amazon_invalid_issue_shape')
        for issue in issues:
            if not isinstance(issue, dict):
                raise AmazonReadError('amazon_invalid_issue_shape')
            for key in ('code', 'severity', 'message'):
                if key in issue and (not isinstance(issue[key], str) or not issue[key].strip()):
                    raise AmazonReadError('amazon_invalid_issue_shape')
            for key in ('attributeNames', 'enforcementActions'):
                if key in issue and (not isinstance(issue[key], list) or
                                     any(not isinstance(value, str) or not value.strip() for value in issue[key])):
                    raise AmazonReadError('amazon_invalid_issue_shape')
            if 'status' in issue:
                _validate_status(issue['status'])
    fulfillment = item.get('fulfillmentAvailability')
    if fulfillment is not None:
        if not isinstance(fulfillment, list):
            raise AmazonReadError('amazon_invalid_fulfillment_shape')
        for entry in fulfillment:
            if not isinstance(entry, dict):
                raise AmazonReadError('amazon_invalid_fulfillment_shape')
            if ('fulfillmentChannelCode' in entry
                    and (not isinstance(entry['fulfillmentChannelCode'], str)
                         or not entry['fulfillmentChannelCode'].strip())):
                raise AmazonReadError('amazon_invalid_fulfillment_shape')
            if 'quantity' in entry:
                quantity = entry['quantity']
                if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                    raise AmazonReadError('amazon_invalid_quantity')
    return item


@dataclass(repr=False)
class AmazonSettings:
    client_id: str
    client_secret: str
    refresh_token: str
    seller_id: str
    marketplace_id: str
    endpoint: str = 'https://sellingpartnerapi-na.amazon.com'
    aws_access_key: str = ''
    aws_secret_key: str = ''
    aws_session_token: str = ''
    aws_region: str = 'us-east-1'

    def __post_init__(self):
        for value in (self.client_id, self.client_secret, self.refresh_token,
                      self.seller_id, self.marketplace_id):
            if (not isinstance(value, str) or not value.strip() or value != value.strip()
                    or any(ord(char) < 32 or ord(char) == 127 for char in value)):
                raise AmazonReadError('amazon_configuration_incomplete')
        if not isinstance(self.endpoint, str):
            raise AmazonReadError('amazon_endpoint_not_allowed')
        self.endpoint = self.endpoint.rstrip('/')
        if self.endpoint not in _ALLOWED_ENDPOINTS:
            raise AmazonReadError('amazon_endpoint_not_allowed')

    @classmethod
    def from_env(cls, env: Mapping[str, str]):
        names = ['AMAZON_SP_API_CLIENT_ID', 'AMAZON_SP_API_CLIENT_SECRET',
                 'AMAZON_SP_API_REFRESH_TOKEN', 'AMAZON_SP_API_SELLER_ID', 'AMAZON_MARKETPLACE_ID']
        if any(not env.get(key) for key in names):
            raise AmazonReadError('amazon_configuration_incomplete')
        endpoint_value = env.get('AMAZON_SP_API_ENDPOINT', cls.endpoint)
        if not isinstance(endpoint_value, str):
            raise AmazonReadError('amazon_endpoint_not_allowed')
        endpoint = endpoint_value.rstrip('/')
        return cls(
            *(env[key] for key in names), endpoint=endpoint,
            aws_access_key=env.get('AMAZON_SP_API_AWS_ACCESS_KEY', env.get('AWS_ACCESS_KEY_ID', '')),
            aws_secret_key=env.get('AMAZON_SP_API_AWS_SECRET_KEY', env.get('AWS_SECRET_ACCESS_KEY', '')),
            aws_session_token=env.get('AMAZON_SP_API_AWS_SESSION_TOKEN', env.get('AWS_SESSION_TOKEN', '')),
            aws_region=env.get('AMAZON_SP_API_AWS_REGION', env.get('AWS_REGION', 'us-east-1')),
        )


class AmazonReadClient:
    def __init__(self, settings: AmazonSettings, client: httpx.Client | None = None):
        self.settings = settings
        self.client = client or httpx.Client(timeout=25, follow_redirects=False)
        self._owned = client is None
        self._token = ''
        self._expires = 0.0

    def close(self):
        if self._owned:
            self.client.close()

    def _access_token(self):
        if self._token and time.monotonic() < self._expires:
            return self._token
        try:
            request = self.client.build_request('POST', 'https://api.amazon.com/auth/o2/token', data={
                'grant_type': 'refresh_token', 'refresh_token': self.settings.refresh_token,
                'client_id': self.settings.client_id, 'client_secret': self.settings.client_secret})
            _strip_sensitive_headers(request)
            response = self.client.send(request, auth=None, follow_redirects=False)
        except httpx.HTTPError:
            raise AmazonReadError('amazon_token_connection_failed') from None
        if response.status_code != 200:
            raise AmazonReadError('amazon_token_rejected', response.status_code)
        try:
            body = response.json()
            access_token = body['access_token']
            expires_in = body['expires_in']
            if (not isinstance(access_token, str) or not access_token.strip()
                    or access_token != access_token.strip()
                    or isinstance(expires_in, bool) or not isinstance(expires_in, int)
                    or expires_in <= 0):
                raise ValueError()
            self._token = access_token
            self._expires = time.monotonic() + max(0, expires_in - 60)
        except (ValueError, KeyError, TypeError):
            raise AmazonReadError('amazon_invalid_token_response') from None
        return self._token

    def _sign_if_configured(self, request: httpx.Request) -> None:
        if self.settings.aws_access_key or self.settings.aws_secret_key:
            if not (self.settings.aws_access_key and self.settings.aws_secret_key):
                raise AmazonReadError('amazon_sigv4_configuration_incomplete')
            try:
                sign_request(
                    request,
                    access_key=self.settings.aws_access_key,
                    secret_key=self.settings.aws_secret_key,
                    region=self.settings.aws_region,
                    session_token=self.settings.aws_session_token or None,
                )
            except ValueError:
                raise AmazonReadError('amazon_sigv4_configuration_incomplete') from None

    def request_json(self, method: str, path: str, *, params: Mapping[str, str] | None = None,
                     payload: Mapping[str, Any] | None = None,
                     allow_mutation: bool = False) -> dict[str, Any]:
        """Call an allow-listed SP-API path with LWA and optional SigV4.

        Mutating methods remain opt-in at the transport boundary; higher-level
        services must still enforce approval and idempotency before calling it.
        """
        method = str(method).upper().strip()
        if method not in {'GET', 'POST', 'PUT', 'PATCH', 'DELETE'}:
            raise AmazonReadError('amazon_method_not_allowed')
        if method != 'GET' and not allow_mutation:
            raise AmazonReadError('amazon_mutation_not_allowed')
        if not isinstance(path, str) or not path.startswith('/') or '://' in path:
            raise AmazonReadError('amazon_path_not_allowed')
        try:
            request = self.client.build_request(
                method, self.settings.endpoint + path,
                headers={'x-amz-access-token': self._access_token(), 'user-agent': 'TeamAmazon/0.1',
                         'accept': 'application/json'},
                params=params or {}, json=dict(payload) if payload is not None else None,
            )
            _strip_sensitive_headers(request, keep_access_token=True)
            self._sign_if_configured(request)
            response = self.client.send(request, auth=None, follow_redirects=False)
        except httpx.HTTPError:
            raise AmazonReadError('amazon_request_connection_failed') from None
        if response.status_code < 200 or response.status_code >= 300:
            codes = {401: 'amazon_unauthorized', 403: 'amazon_access_denied', 404: 'amazon_not_found',
                     409: 'amazon_conflict', 429: 'amazon_rate_limited'}
            raise AmazonReadError(codes.get(response.status_code, 'amazon_request_failed'), response.status_code)
        try:
            body = response.json()
        except ValueError:
            raise AmazonReadError('amazon_invalid_json_response') from None
        if not isinstance(body, dict):
            raise AmazonReadError('amazon_invalid_json_response')
        return body

    def get_listing(self, sku: str) -> dict:
        if not isinstance(sku, str) or not sku.strip() or len(sku) > 200:
            raise AmazonReadError('amazon_invalid_sku')
        path = '/listings/2021-08-01/items/' + quote(self.settings.seller_id, safe='') + '/' + quote(sku, safe='')
        try:
            request = self.client.build_request('GET', self.settings.endpoint + path,
                headers={'x-amz-access-token': self._access_token(), 'user-agent': 'TeamAmazon/0.1'},
                params={'marketplaceIds': self.settings.marketplace_id,
                        'includedData': 'summaries,attributes,issues,offers,fulfillmentAvailability'})
            _strip_sensitive_headers(request, keep_access_token=True)
            self._sign_if_configured(request)
            response = self.client.send(request, auth=None, follow_redirects=False)
        except httpx.HTTPError:
            raise AmazonReadError('amazon_listing_connection_failed') from None
        if response.status_code != 200:
            codes = {403: 'amazon_access_denied', 404: 'amazon_listing_not_found', 429: 'amazon_rate_limited'}
            raise AmazonReadError(codes.get(response.status_code, 'amazon_listing_failed'), response.status_code)
        try:
            body = response.json()
        except ValueError:
            raise AmazonReadError('amazon_invalid_listing_response') from None
        if not isinstance(body, dict) or body.get('sku') != sku:
            raise AmazonReadError('amazon_listing_identity_mismatch')
        return _validate_listing_item(body, self.settings.marketplace_id, expected_sku=sku)

    @staticmethod
    def _is_valid_page_token(value: Any, *, allow_empty: bool = False) -> bool:
        if not isinstance(value, str) or len(value) > 2000:
            return False
        if not allow_empty and not value.strip():
            return False
        if value and not value.strip():
            return False
        return not any(ord(char) < 32 or ord(char) == 127 for char in value)

    def search_listings(self, page_token: str | None = None) -> dict:
        """Fetch a bounded page of actual seller listings; never changes Amazon data."""
        if page_token is not None and not self._is_valid_page_token(page_token, allow_empty=True):
            raise AmazonReadError('amazon_invalid_page_token')
        params = {'marketplaceIds': self.settings.marketplace_id, 'pageSize': '20',
                  'includedData': 'summaries,issues,fulfillmentAvailability'}
        if page_token:
            params['pageToken'] = page_token
        path = '/listings/2021-08-01/items/' + quote(self.settings.seller_id, safe='')
        try:
            request = self.client.build_request('GET', self.settings.endpoint + path,
                headers={'x-amz-access-token': self._access_token(), 'user-agent': 'TeamAmazon/0.1'}, params=params)
            _strip_sensitive_headers(request, keep_access_token=True)
            self._sign_if_configured(request)
            response = self.client.send(request, auth=None, follow_redirects=False)
        except httpx.HTTPError:
            raise AmazonReadError('amazon_search_connection_failed') from None
        if response.status_code != 200:
            raise AmazonReadError('amazon_search_failed', response.status_code)
        try:
            body = response.json()
        except ValueError:
            raise AmazonReadError('amazon_invalid_search_response') from None
        if not isinstance(body, dict) or not isinstance(body.get('items'), list):
            raise AmazonReadError('amazon_invalid_search_response')
        if len(body['items']) > 20:
            raise AmazonReadError('amazon_page_size_exceeded')
        pagination = body.get('pagination')
        if pagination is not None:
            if not isinstance(pagination, dict):
                raise AmazonReadError('amazon_invalid_search_response')
            next_token = pagination.get('nextToken')
            if next_token is not None and not self._is_valid_page_token(next_token, allow_empty=False):
                raise AmazonReadError('amazon_invalid_page_token')
        seen_skus: set[str] = set()
        validated_items = []
        for item in body['items']:
            validated = _validate_listing_item(item, self.settings.marketplace_id)
            if validated['sku'] in seen_skus:
                raise AmazonReadError('amazon_duplicate_sku_page')
            seen_skus.add(validated['sku'])
            validated_items.append(validated)
        body['items'] = validated_items
        return body
