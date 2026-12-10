from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from tests.test_browser_e2e import InMemoryE2EDB
from tests.test_runtime_governance_api import _setup_auth


def test_agent_job_routes_requested_read_tool_through_gateway(monkeypatch):
    scope = {"operation_id": "op-tools", "account_id": "acct-tools", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope,
            "specialty": "catalog",
            "payload": {
                "objective": "validar produtos observados",
                "tool_calls": [{
                    "name": "sql_read_products",
                    "mode": "read",
                    "args": {"account_id": scope["account_id"], "marketplace_id": scope["marketplace_id"]},
                }, {
                    "name": "amazon_read_listing",
                    "mode": "read",
                    "args": {"account_id": scope["account_id"], "marketplace_id": scope["marketplace_id"], "sku": "SKU-1"},
                }],
            },
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        stored = result.json()
        requested = stored["result"]["tool_context"]["requested_tools"]
        assert requested[0]["name"] == "sql_read_products"
        assert requested[0]["status"] == "allowed"
        assert requested[1]["name"] == "amazon_read_listing"
        assert requested[1]["status"] == "denied"
        assert any(event["tool"] == "sql_read_products" and event["status"] == "allowed"
                   for event in stored["result"]["tool_audit"])
