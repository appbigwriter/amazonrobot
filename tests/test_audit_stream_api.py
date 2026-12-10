from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from tests.test_runtime_governance_api import _setup_auth


class AuditStreamBackend:
    def list_audit_page(self, _context, **_filters):
        return {
            "items": [{
                "id": "evt-1", "action": "product:read", "object_type": "product",
                "object_id": "prod-1", "result": "recorded", "occurred_at": "2026-12-10T12:00:00Z",
            }],
            "next_cursor": None,
            "coverage": "complete",
        }

    def append_audit(self, *_args, **_kwargs):
        return None


def test_audit_stream_emits_changed_snapshot_and_completion(monkeypatch):
    scope = {"operation_id": "op-stream", "account_id": "acct-stream", "marketplace_id": "mkt-stream"}
    _admin, _operator, viewer = _setup_auth(monkeypatch, scope)
    with TestClient(create_app(WorkerPlatform(AuditStreamBackend()))) as client:
        response = client.get(
            "/api/audit/stream",
            params={**scope, "duration_seconds": 1, "interval_seconds": 1},
            headers=viewer,
        )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: audit" in response.text
    assert '"evt-1"' in response.text
    assert "event: complete" in response.text


def test_audit_stream_requires_read_authorization(monkeypatch):
    scope = {"operation_id": "op-stream-denied", "account_id": "acct-stream", "marketplace_id": "mkt-stream"}
    _admin, _operator, _viewer = _setup_auth(monkeypatch, scope)
    with TestClient(create_app(WorkerPlatform(AuditStreamBackend()))) as client:
        response = client.get("/api/audit/stream", params={**scope, "duration_seconds": 1})
    assert response.status_code == 401
