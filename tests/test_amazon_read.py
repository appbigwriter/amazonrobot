import httpx
import pytest
from team_amazon.amazon_read import AmazonReadClient, AmazonReadError, AmazonSettings


def test_listing_reads_only_and_reuses_token():
    calls = []
    def handle(request):
        calls.append(request)
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'secret', 'expires_in': 3600})
        assert request.method == 'GET'
        assert request.headers['x-amz-access-token'] == 'secret'
        assert request.url.params['marketplaceIds'] == 'market'
        return httpx.Response(200, json={'sku': 'sku / 1', 'summaries': [{'marketplaceId': 'market'}]})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'), httpx.Client(transport=httpx.MockTransport(handle)))
    client.get_listing('sku / 1')
    client.get_listing('sku / 1')
    assert len(calls) == 3
    assert '%2F' in str(calls[-1].url)


def test_listing_requests_strip_client_auth_and_cookie_defaults():
    def handle(request):
        assert request.headers.get('authorization') is None
        assert request.headers.get('cookie') is None
        assert request.headers.get('proxy-authorization') is None
        if request.url.host == 'api.amazon.com':
            assert request.headers.get('x-amz-access-token') is None
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        assert request.headers['x-amz-access-token'] == 'token'
        return httpx.Response(200, json={'sku': 'sku'})
    client = AmazonReadClient(
        AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
        httpx.Client(transport=httpx.MockTransport(handle), headers={
            'Authorization': 'Bearer user-secret', 'Cookie': 'session=private',
            'Proxy-Authorization': 'Basic private', 'x-amz-access-token': 'stale-token',
        }, auth=('default-user', 'default-password')),
    )
    assert client.get_listing('sku')['sku'] == 'sku'


def test_amazon_errors_do_not_reveal_response_secrets():
    def handle(request):
        return httpx.Response(403, json={'access_token': 'sensitive'})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'), httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError) as error:
        client.get_listing('sku')
    assert str(error.value) == 'amazon_token_rejected'
    assert 'sensitive' not in str(error.value)


def test_endpoint_credentials_cannot_be_sent_to_other_host():
    env = dict(AMAZON_SP_API_CLIENT_ID='id', AMAZON_SP_API_CLIENT_SECRET='secret', AMAZON_SP_API_REFRESH_TOKEN='refresh',
               AMAZON_SP_API_SELLER_ID='seller', AMAZON_MARKETPLACE_ID='market', AMAZON_SP_API_ENDPOINT='https://example.com')
    with pytest.raises(AmazonReadError, match='endpoint_not_allowed'):
        AmazonSettings.from_env(env)


def test_environment_endpoint_rejects_non_string_without_attribute_error():
    env = dict(AMAZON_SP_API_CLIENT_ID='id', AMAZON_SP_API_CLIENT_SECRET='secret', AMAZON_SP_API_REFRESH_TOKEN='refresh',
               AMAZON_SP_API_SELLER_ID='seller', AMAZON_MARKETPLACE_ID='market', AMAZON_SP_API_ENDPOINT=123)
    with pytest.raises(AmazonReadError, match='endpoint_not_allowed'):
        AmazonSettings.from_env(env)


def test_search_returns_live_page_and_preserves_cursor():
    def handle(request):
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        assert request.method == 'GET'
        assert request.url.params['pageToken'] == 'next-page'
        assert request.url.params['pageSize'] == '20'
        return httpx.Response(200, json={'items': [{'sku': 'sku'}], 'pagination': {}})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'), httpx.Client(transport=httpx.MockTransport(handle)))
    assert client.search_listings('next-page')['items'][0]['sku'] == 'sku'


def test_direct_settings_constructor_rejects_untrusted_endpoint():
    with pytest.raises(AmazonReadError, match='endpoint_not_allowed'):
        AmazonSettings('id', 'secret', 'refresh', 'seller', 'market', endpoint='https://attacker.example')


@pytest.mark.parametrize('value', [None, 1, '   '])
def test_direct_settings_constructor_rejects_missing_credential_values(value):
    with pytest.raises(AmazonReadError, match='configuration_incomplete'):
        AmazonSettings(value, 'secret', 'refresh', 'seller', 'market')


@pytest.mark.parametrize('field', ['seller', 'marketplace'])
def test_settings_reject_identifier_with_peripheral_whitespace(field):
    kwargs = {'seller_id': ' seller ' if field == 'seller' else 'seller',
              'marketplace_id': ' market ' if field == 'marketplace' else 'market'}
    with pytest.raises(AmazonReadError, match='configuration_incomplete'):
        AmazonSettings('id', 'secret', 'refresh', kwargs['seller_id'], kwargs['marketplace_id'])


@pytest.mark.parametrize('field', ['client_id', 'client_secret', 'refresh_token'])
def test_settings_reject_credential_with_peripheral_whitespace(field):
    values = {'client_id': 'id', 'client_secret': 'secret', 'refresh_token': 'refresh'}
    values[field] = ' ' + values[field]
    with pytest.raises(AmazonReadError, match='configuration_incomplete'):
        AmazonSettings(values['client_id'], values['client_secret'], values['refresh_token'], 'seller', 'market')


@pytest.mark.parametrize('field', ['client_id', 'client_secret', 'refresh_token', 'seller_id', 'marketplace_id'])
def test_settings_reject_control_characters(field):
    values = {
        'client_id': 'id', 'client_secret': 'secret', 'refresh_token': 'refresh',
        'seller_id': 'seller', 'marketplace_id': 'market',
    }
    values[field] += '\nvalue'
    with pytest.raises(AmazonReadError, match='configuration_incomplete'):
        AmazonSettings(values['client_id'], values['client_secret'], values['refresh_token'],
                       values['seller_id'], values['marketplace_id'])


@pytest.mark.parametrize('sku', [None, 1, '   ', 's' * 201])
def test_listing_rejects_invalid_sku_without_network_call(sku):
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(lambda _request: pytest.fail('network called'))))
    with pytest.raises(AmazonReadError, match='invalid_sku'):
        client.get_listing(sku)


def test_empty_access_token_is_invalid_and_not_cached():
    def handle(request):
        return httpx.Response(200, json={'access_token': ' ', 'expires_in': 3600})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'), httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='invalid_token_response'):
        client.get_listing('sku')


def test_padded_access_token_is_invalid_and_not_cached():
    def handle(request):
        return httpx.Response(200, json={'access_token': ' token ', 'expires_in': 3600})

    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='invalid_token_response'):
        client.get_listing('sku')


@pytest.mark.parametrize('expires_in', [None, True, 1.5, 0, -1, '3600'])
def test_invalid_token_expiry_is_not_cached(expires_in):
    def handle(request):
        return httpx.Response(200, json={'access_token': 'token', 'expires_in': expires_in})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='invalid_token_response'):
        client.get_listing('sku')


@pytest.mark.parametrize('item,code', [
    ({'sku': 'sku', 'summaries': {'marketplaceId': 'market'}}, 'invalid_summary_shape'),
    ({'sku': 'sku', 'summaries': [{}]}, 'invalid_summary_shape'),
    ({'sku': 'sku', 'summaries': [{'marketplaceId': 'other'}]}, 'marketplace_mismatch'),
    ({'sku': 'sku', 'summaries': [{'marketplaceId': 'market', 'status': [True]}]}, 'invalid_status'),
    ({'sku': 'sku', 'summaries': [{'marketplaceId': 'market', 'status': []}]}, 'invalid_status'),
    ({'sku': 'sku', 'summaries': [{'marketplaceId': 'market', 'status': ' '}]}, 'invalid_status'),
    ({'sku': 'sku', 'summaries': [{'marketplaceId': 'market', 'status': [' ']}]}, 'invalid_status'),
    ({'sku': 'sku', 'issues': {'severity': 'ERROR'}}, 'invalid_issue_shape'),
    ({'sku': 'sku', 'issues': [{'severity': 1}]}, 'invalid_issue_shape'),
    ({'sku': 'sku', 'issues': [{'code': ' '}]}, 'invalid_issue_shape'),
    ({'sku': 'sku', 'issues': [{'attributeNames': [' ']}]}, 'invalid_issue_shape'),
    ({'sku': 'sku', 'attributes': []}, 'invalid_attribute_shape'),
    ({'sku': 'sku', 'fulfillmentAvailability': {'quantity': 1}}, 'invalid_fulfillment_shape'),
    ({'sku': 'sku', 'fulfillmentAvailability': [{'fulfillmentChannelCode': ' '}]}, 'invalid_fulfillment_shape'),
    ({'sku': 'sku', 'fulfillmentAvailability': [{'quantity': True}]}, 'invalid_quantity'),
    ({'sku': 'sku', 'fulfillmentAvailability': [{'quantity': -1}]}, 'invalid_quantity'),
])
def test_listing_shape_validation_is_strict(item, code):
    def handle(request):
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        return httpx.Response(200, json=item)
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'), httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match=code):
        client.get_listing('sku')


def test_search_rejects_blank_sku_shape():
    def handle(request):
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        return httpx.Response(200, json={'items': [{'sku': '   '}]})

    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='invalid_listing_shape'):
        client.search_listings()


def test_search_rejects_repeated_skus_before_returning_page():
    def handle(request):
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        return httpx.Response(200, json={'items': [{'sku': 'same'}, {'sku': 'same'}]})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'), httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='duplicate_sku_page'):
        client.search_listings()


def test_search_rejects_oversized_sku_shape():
    def handle(request):
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        return httpx.Response(200, json={'items': [{'sku': 's' * 201}]})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='invalid_listing_shape'):
        client.search_listings()


@pytest.mark.parametrize('page_token', [1, '   ', 't\ntoken', 't' * 2001])
def test_search_rejects_invalid_page_token_without_network_call(page_token):
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(lambda _request: pytest.fail('network called'))))
    with pytest.raises(AmazonReadError, match='invalid_page_token'):
        client.search_listings(page_token)


@pytest.mark.parametrize('pagination', [{'nextToken': '   '}, {'nextToken': 'next\ntoken'}, {'nextToken': 1}, []])
def test_search_rejects_malformed_pagination(pagination):
    def handle(request):
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        return httpx.Response(200, json={'items': [{'sku': 'sku'}], 'pagination': pagination})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='invalid_search_response|invalid_page_token'):
        client.search_listings()


def test_search_rejects_page_larger_than_server_bound():
    def handle(request):
        if request.url.host == 'api.amazon.com':
            return httpx.Response(200, json={'access_token': 'token', 'expires_in': 3600})
        return httpx.Response(200, json={'items': [{'sku': f'sku-{index}'} for index in range(21)]})
    client = AmazonReadClient(AmazonSettings('id', 'secret', 'refresh', 'seller', 'market'),
                              httpx.Client(transport=httpx.MockTransport(handle)))
    with pytest.raises(AmazonReadError, match='page_size_exceeded'):
        client.search_listings()
