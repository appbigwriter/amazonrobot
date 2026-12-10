from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from tests.test_runtime_governance_api import _setup_auth


class ContextDiscoveryBackend:
    def list_operation_contexts(self, _context, *, limit=100):
        return [{
            "operation_id": "op-contexts", "account_id": "acct-1", "marketplace_id": "ATVPDKIKX0DER",
            "account_name": "Conta 1", "marketplace_name": "Estados Unidos", "currency": "USD",
            "timezone": "UTC", "language": "en_US", "active": True,
        }][:limit]

    def append_audit(self, *_args, **_kwargs):
        return None


def test_available_contexts_is_read_only_and_authenticated(monkeypatch):
    scope = {"operation_id": "op-contexts", "account_id": "acct-1", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, _operator, viewer = _setup_auth(monkeypatch, scope)
    with TestClient(create_app(WorkerPlatform(ContextDiscoveryBackend()))) as client:
        response = client.get("/api/contexts/available", params=scope, headers=viewer)
        assert response.status_code == 200, response.text
        assert response.json()["items"][0]["account_id"] == "acct-1"
        assert response.json()["external_mutation"] is False
        denied = client.get("/api/contexts/available", params=scope)
        assert denied.status_code == 401
