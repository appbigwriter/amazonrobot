from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
import team_amazon.api_service as api_service
from app.contracts import AgentResult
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
        assert stored["result"]["agent"] == {
            "specialty": "catalog", "version": "v1",
            "output_fields": ["status", "findings", "missing_data"],
            "tool_names": [], "policy": {},
        }
        requested = stored["result"]["tool_context"]["requested_tools"]
        assert requested[0]["name"] == "sql_read_products"
        assert requested[0]["status"] == "allowed"
        assert requested[1]["name"] == "amazon_read_listing"
        assert requested[1]["status"] == "denied"
        assert any(event["tool"] == "sql_read_products" and event["status"] == "allowed"
                   for event in stored["result"]["tool_audit"])


def test_agent_job_records_llm_provider_failure_without_stranding_job(monkeypatch):
    scope = {"operation_id": "op-llm-failure", "account_id": "acct-llm-failure", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def fail_provider(*_args, **_kwargs):
        raise api_service.InterviewAIError("openai_connection_failed")

    monkeypatch.setattr(api_service, "advise_operation", fail_provider)
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "catalog",
            "payload": {"objective": "enriquecer diagnóstico", "use_llm": True},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        body = result.json()
        assert body["status"] in {"completed", "waiting_data"}
        assert body["result"]["llm_error"] == "openai_connection_failed"
        assert body["cost_status"] == "unknown"
        assert body["result"]["provider"] == "openai"
        assert body["result"]["provider_status"] == "failed"


def test_agent_job_reports_missing_provider_credentials_without_calling_llm(monkeypatch):
    scope = {"operation_id": "op-llm-missing", "account_id": "acct-llm-missing", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    called = {"value": False}

    def should_not_call(*_args, **_kwargs):
        called["value"] = True
        raise AssertionError("provider must not be called without credentials")

    monkeypatch.setattr(api_service, "advise_operation", should_not_call)
    platform = WorkerPlatform(InMemoryE2EDB())
    monkeypatch.setattr(platform, "_llm_runtime_env", lambda: {})
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "catalog", "payload": {"objective": "avaliar produto", "provider": "openai"},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        body = result.json()
        assert called["value"] is False
        assert body["result"]["provider"] == "openai"
        assert body["result"]["provider_status"] == "missing_credentials"
        assert body["result"]["llm_error"] == "openai_credentials_missing"


def test_blocked_agent_run_skips_paid_provider(monkeypatch):
    scope = {"operation_id": "op-llm-blocked", "account_id": "acct-llm-blocked", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    called = {"value": False}

    def should_not_call(*_args, **_kwargs):
        called["value"] = True
        raise AssertionError("blocked run must not call paid provider")

    monkeypatch.setattr(api_service, "advise_operation", should_not_call)
    monkeypatch.setattr(api_service.SessionExecutor, "execute", lambda *_args, **_kwargs: AgentResult(
        "blocked", errors=[{"code": "limit_exceeded", "message": "max_steps"}]))
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "catalog",
            "payload": {"objective": "avaliar produto", "use_llm": True},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        body = result.json()
        assert called["value"] is False
        assert body["status"] == "blocked"
        assert body["result"]["provider_status"] == "skipped_run_blocked"
        assert body["result"]["llm_error"] == "agent_run_blocked"


def test_agent_job_rejects_unknown_provider_without_external_call(monkeypatch):
    scope = {"operation_id": "op-provider-unknown", "account_id": "acct-provider-unknown", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "catalog", "payload": {"objective": "avaliar produto", "provider": "vendor-x"},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        body = result.json()
        assert body["result"]["provider"] == "deterministic"
        assert body["result"]["provider_status"] == "unsupported_provider"
        assert body["result"]["llm_error"] == "agent_provider_unsupported"


def test_agent_job_sends_authorized_facts_and_gateway_observations_to_llm(monkeypatch):
    scope = {"operation_id": "op-llm-facts", "account_id": "acct-llm-facts", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    captured = {}

    def capture_facts(facts, message, **_kwargs):
        captured.update(facts)
        assert message == "avaliar produto"
        return {"status": "advice", "provider": "openai", "usage": {}, "answer": "ok",
                "questions": [], "facts": [], "hypotheses": [], "missing_data": [], "evidence_refs": []}

    monkeypatch.setattr(api_service, "advise_operation", capture_facts)
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "catalog",
            "payload": {"objective": "avaliar produto", "use_llm": True,
                        "product": {"id": "p-1"}, "evidence": [{"ref": "ev-1"}],
                        "secret_like_control": "must-not-be-forwarded"},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        assert captured["product"] == {"id": "p-1"}
        assert captured["evidence"] == [{"ref": "ev-1"}]
        assert captured["tool_context"]["products_in_context"] >= 0
        assert "secret_like_control" not in captured


def test_finance_agent_can_use_scoped_economics_tool(monkeypatch):
    scope = {"operation_id": "op-finance-tool", "account_id": "acct-finance-tool", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "finance",
            "payload": {"objective": "calcular margem", "tool_calls": [{
                "name": "calculate_economics", "mode": "read",
                "args": {
                    **scope, "price": "100", "unit_cost": "30", "fees": "10",
                    "shipping": "5", "taxes": "5", "packaging": "2",
                    "currency": "USD", "observed_on": "2026-12-10",
                },
            }]},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        requested = result.json()["result"]["tool_context"]["requested_tools"]
        assert requested[0]["status"] == "allowed"
        assert requested[0]["output"]["unit_contribution"] == "48"


def test_market_agent_gets_default_report_snapshot_tool(monkeypatch):
    scope = {"operation_id": "op-market-default", "account_id": "acct-market-default", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    for name in ("AMAZON_SP_API_CLIENT_ID", "AMAZON_SP_API_CLIENT_SECRET", "AMAZON_SP_API_REFRESH_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(api_service.SpApiReportsClient, "fetch_latest_report_rows", lambda *_args, **_kwargs: {
        "status": "reports_credentials_missing", "external_mutation": False,
    })
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "market", "payload": {"objective": "avaliar descoberta"},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        requested = result.json()["result"]["tool_context"]["requested_tools"]
        report = next(item for item in requested if item["name"] == "amazon_read_report_snapshot")
        assert report["status"] == "allowed"
        assert report["output"]["external_mutation"] is False
        assert report["output"]["status"] == "reports_credentials_missing"


def test_catalog_agent_gets_scoped_catalog_pricing_tool_for_asin(monkeypatch):
    scope = {"operation_id": "op-catalog-tool", "account_id": "acct-catalog-tool", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)

    class FakeCatalogPricing:
        def __init__(self, _vault):
            pass

        def fetch_catalog_item(self, *, asin, marketplace_id):
            return {"status": "observed", "asin": asin, "marketplace_id": marketplace_id}

        def fetch_competitive_pricing(self, *, asin, marketplace_id):
            return {"status": "observed", "asin": asin, "marketplace_id": marketplace_id}

    monkeypatch.setattr(api_service, "SpApiCatalogPricingClient", FakeCatalogPricing)
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", scope["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", scope["marketplace_id"])
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "catalog",
            "payload": {"objective": "avaliar preço", "asin": "B000123456"},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        requested = result.json()["result"]["tool_context"]["requested_tools"]
        pricing = next(item for item in requested if item["name"] == "amazon_read_catalog_pricing")
        assert pricing["status"] == "allowed"
        assert pricing["output"]["external_mutation"] is False


def test_agent_job_uses_explicit_llm_token_rates_for_usage_cost(monkeypatch):
    scope = {"operation_id": "op-llm-cost", "account_id": "acct-llm-cost", "marketplace_id": "ATVPDKIKX0DER"}
    _admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("TEAM_AMAZON_LLM_INPUT_USD_PER_1K", "0.001")
    monkeypatch.setenv("TEAM_AMAZON_LLM_OUTPUT_USD_PER_1K", "0.002")
    monkeypatch.setattr(api_service, "advise_operation", lambda *_args, **_kwargs: {
        "status": "advice", "provider": "openai", "usage": {
            "input_tokens": 1000, "output_tokens": 500, "total_tokens": 1500,
        }, "answer": "ok", "questions": [], "facts": [], "hypotheses": [],
        "missing_data": [], "evidence_refs": [],
    })
    platform = WorkerPlatform(InMemoryE2EDB())
    with TestClient(create_app(platform)) as client:
        queued = client.post("/api/agents/jobs", headers=operator, json={
            "context": scope, "specialty": "catalog",
            "payload": {"objective": "precificar uso", "use_llm": True},
        })
        assert queued.status_code == 201, queued.text
        job = queued.json()
        result = client.post(f"/api/agents/jobs/{job['id']}/run", headers=operator, json={
            "context": scope, "expected_version": job["version"],
        })
        assert result.status_code == 200, result.text
        body = result.json()
        assert body["cost_status"] == "estimated"
        usage = client.get("/api/usage", headers=operator, params={**scope}).json()
        assert usage["items"][0]["cost"] == "0.002000"
