import json
import httpx
import pytest
from team_amazon.listing_ai import generate_listing, ListingAIError


def test_draft_is_structured_unpublished_and_omits_sensitive_fields():
    def handle(request):
        body = json.loads(request.content)
        assert 'secret_data' not in body['input']
        assert body['store'] is False
        draft = {'title': 'Produto', 'bullet_points': [], 'description': '', 'backend_search_terms': '',
                 'missing_data': ['material'], 'review_warnings': ['Revisar categoria']}
        return httpx.Response(200, json={'id': 'r1', 'status': 'completed', 'output': [
            {'type': 'message', 'content': [{'type': 'output_text', 'text': json.dumps(draft)}]}]})
    result = generate_listing({'name': 'Produto', 'secret_data': 'do not send'}, api_key='secret',
                              client=httpx.Client(transport=httpx.MockTransport(handle)))
    assert result['status'] == 'draft'
    assert result['authorization_required']


def test_incomplete_generation_is_not_valid_draft():
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={'status': 'incomplete', 'output': []})))
    with pytest.raises(ListingAIError, match='incomplete'):
        generate_listing({'name': 'Product'}, api_key='secret', client=client)
