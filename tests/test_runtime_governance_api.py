from __future__ import annotations

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.persistence import PostgresPersistence
from tests.test_browser_e2e import InMemoryE2EDB


def _setup_auth(monkeypatch, scope: dict[str, str]):
    monkeypatch.setenv("CONTROL_TOWER_PROJECT_ID", scope["operation_id"])
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", scope["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_ADMIN_TOKEN", "gov-admin")
    monkeypatch.setenv("AUTHORITY_ADMIN_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_ADMIN_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_ADMIN_MARKETPLACES", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_TOKEN", "gov-op")
    monkeypatch.setenv("AUTHORITY_OPERATOR_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_TOKEN", "gov-view")
    monkeypatch.setenv("AUTHORITY_VIEWER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_MARKETPLACES", scope["marketplace_id"])
    return (
        {"Authorization": "Bearer gov-admin"},
        {"Authorization": "Bearer gov-op"},
        {"Authorization": "Bearer gov-view"},
    )


def test_agent_jobs_pause_usage_and_dynamic_access_autonomy_ops_health(monkeypatch, tmp_path):
    scope = {"operation_id": "op-gov", "account_id": "acct-gov", "marketplace_id": "ATVPDKIKX0DER"}
    admin, operator, viewer = _setup_auth(monkeypatch, scope)
    db = InMemoryE2EDB()
    app = create_app(WorkerPlatform(db))  # type: ignore[arg-type]

    with TestClient(app) as client:
        preflight = client.get("/api/ops/preflight", params=scope, headers=operator)
        assert preflight.status_code == 200
        assert preflight.json()["secrets_exposed"] is False

        # GAP-05: Enqueue agent job, pause blocks execution, resume executes & writes usage_events (cost unknown)
        enqueued = client.post("/api/agents/jobs", json={
            "context": scope, "specialty": "catalog", "payload": {"sku": "SKU-1"},
        }, headers=operator)
        assert enqueued.status_code == 201, enqueued.text
        job = enqueued.json()
        assert job["status"] == "queued"

        req_pause = client.post("/api/pause/request", json={"context": scope, "reason": "janela manutenção"}, headers=admin)
        assert req_pause.status_code == 200
        paused_run = client.post(f"/api/agents/jobs/{job['id']}/run", json={
            "context": scope, "expected_version": job["version"],
        }, headers=operator)
        assert paused_run.status_code == 200
        assert paused_run.json()["status"] == "paused"

        confirm_pause = client.post("/api/pause/confirm", json={
            "context": scope, "expected_version": req_pause.json()["version"],
        }, headers=admin)
        resumed = client.post("/api/pause/resume", json={
            "context": scope, "expected_version": confirm_pause.json()["version"],
        }, headers=admin)
        assert resumed.json()["status"] == "running"

        executed = client.post(f"/api/agents/jobs/{job['id']}/run", json={
            "context": scope, "expected_version": paused_run.json()["version"],
        }, headers=operator)
        assert executed.status_code == 200, executed.text
        done_job = executed.json()
        assert done_job["steps"] >= 1
        assert done_job["cost_status"] == "unknown"
        assert done_job["usage_event_id"] is not None

        # GAP-06: Dynamic DB access grant creation, scoped authentication, revocation, and persistent autonomy rules
        assert client.post("/api/access/grants", json={
            "context": scope, "user_id": "alice", "display_name": "Alice", "role": "operator",
        }, headers=operator).status_code == 403

        granted = client.post("/api/access/grants", json={
            "context": scope, "user_id": "alice", "display_name": "Alice", "role": "operator",
        }, headers=admin)
        assert granted.status_code == 201, granted.text
        alice_token = granted.json()["issued_token_once"]
        assert alice_token.startswith("ta_")

        # Authenticate using dynamic token (login + API call), then revoke and verify rejection
        sess = client.post("/api/session", json={"authority_token": alice_token})
        assert sess.status_code == 200
        assert sess.json()["user_id"] == "alice"

        alice_hdrs = {"Authorization": f"Bearer {alice_token}"}
        assert client.get("/api/dashboard", params=scope, headers=alice_hdrs).status_code == 200
        assert client.get("/api/cases", params=scope, headers=alice_hdrs).status_code == 200
        assert client.get("/api/cases", params={**scope, "account_id": "other-acct"}, headers=alice_hdrs).status_code == 403

        revoked_grant = client.post(f"/api/access/grants/{granted.json()['id']}/revoke", json={
            "context": scope, "expected_version": granted.json()["version"],
        }, headers=admin)
        assert revoked_grant.status_code == 200
        assert revoked_grant.json()["active"] is False
        assert client.get("/api/cases", params=scope, headers=alice_hdrs).status_code == 403

        # Persistent autonomy rule: configure, simulate within/outside bounds, revoke
        rule_res = client.post("/api/autonomy/rules", json={
            "context": scope, "rule_ref": "pricing-cap", "action_class": "price_adjust",
            "min_amount": "5.00", "max_amount": "50.00", "currency": "USD",
        }, headers=admin)
        assert rule_res.status_code == 201
        sim_ok = client.post("/api/autonomy/rules/pricing-cap/simulate", json={
            "context": scope, "action_class": "price_adjust", "amount": "20.00",
        }, headers=viewer).json()
        assert sim_ok["status"] == "allowed" and sim_ok["external_mutation"] is False
        sim_over = client.post("/api/autonomy/rules/pricing-cap/simulate", json={
            "context": scope, "action_class": "price_adjust", "amount": "90.00",
        }, headers=viewer).json()
        assert sim_over["status"] == "review"
        rev_rule = client.post("/api/autonomy/rules/pricing-cap/revoke", json={
            "context": scope, "expected_version": rule_res.json()["version"],
        }, headers=admin)
        assert rev_rule.json()["status"] == "revoked"

        # GAP-12: Ops posture, incident triage, fail-closed restore gate, retention dry-run
        monkeypatch.setenv("TEAM_AMAZON_AGENT_LLM_ENABLED", "true")
        monkeypatch.setenv("TEAM_AMAZON_WORKER_HEARTBEAT_PATH", str(tmp_path / "worker.heartbeat"))
        monkeypatch.delenv("TEAM_AMAZON_LLM_INPUT_USD_PER_1K", raising=False)
        monkeypatch.delenv("TEAM_AMAZON_LLM_OUTPUT_USD_PER_1K", raising=False)
        posture = client.get("/api/ops/posture", params=scope, headers=viewer).json()
        assert posture["audit_redaction_active"] is True
        assert posture["rls_isolation_enforced"] is True
        assert posture["worker_daemon_ready"] is True
        assert posture["worker_heartbeat_exists"] is False
        assert posture["worker_heartbeat_fresh"] is False
        assert posture["llm_cost_pricing_configured"] is False
        assert "llm_cost_pricing_not_configured" in posture["pending_infra_items"]

        inc = client.post("/api/ops/incidents/triage", json={
            "context": scope, "incident_id": "inc-1", "observed_at": "2026-12-10T10:00:00Z",
            "severity": "high", "source": "connector", "summary": "Bearer secret123 timeout",
            "evidence_refs": ["ev-1"],
        }, headers=operator)
        assert inc.status_code == 201
        assert "[REDACTED]" in inc.json()["summary"]
        assert inc.json()["escalation_required"] is True

        blocked_restore = client.post("/api/ops/restore-gate", json={
            "context": scope, "backup_ref": "bk-1", "backup_status": "validated",
            "restore_status": "consistent", "external_state_known": False, "audit_preserved": True,
        }, headers=admin).json()
        assert blocked_restore["status"] == "blocked"
        assert "external_state_unknown" in blocked_restore["blockers"]

        sweep = client.post("/api/ops/retention/sweep", json={"context": scope, "dry_run": True}, headers=admin).json()
        assert sweep["audit_events_preserved"] is True

        # GAP-14 & GAP-15: Expanded capabilities matrix & Account Health / Program Support assessment
        caps = client.get("/api/integrations/capabilities", params=scope, headers=viewer).json()
        assert len(caps["items"]) >= 6
        assert any(c["id"] == "amazon:ads-api" and c["write_mode"] == "not_supported" for c in caps["items"])
        catalog_pricing = next(c for c in caps["items"] if c["id"] == "amazon:catalog-pricing")
        assert catalog_pricing["read_mode"] == "unavailable"
        assert catalog_pricing["constraints"]["external_mutation"] is False

        ah = client.post("/api/account-health/assess", json={
            "context": scope, "observed_at": "2026-12-10T10:00:00Z", "access": False, "notices": [],
        }, headers=operator).json()
        assert ah["external_mutation"] == "not_executed"
        assert "account_notices_access" in ah["missing_data"]

        ps = client.post("/api/programs/support/assess", json={
            "context": scope, "assessment_id": "ps-1", "program": "brand_registry",
            "need": "Proteção", "availability": "unknown", "eligibility": "unknown",
            "evidence_refs": ["ev-1"], "support_recipient": "seller-central",
            "support_channel": "manual_dossier", "support_body": "Authorization: Bearer abc123",
        }, headers=operator).json()
        assert ps["external_mutation"] == "not_executed"
        assert "[REDACTED]" in ps["support_dossier"]["body"]


def test_ads_budget_update_is_prepare_only_without_execute_permission(monkeypatch):
    scope = {"operation_id": "op-ads-budget", "account_id": "acct-ads-budget", "marketplace_id": "ATVPDKIKX0DER"}
    admin, operator, _viewer = _setup_auth(monkeypatch, scope)
    db = InMemoryE2EDB()
    with TestClient(create_app(WorkerPlatform(db))) as client:
        prepared = client.post("/api/ads/campaigns/budget", json={
            "context": scope, "campaign_id": "camp-1", "current_budget": "10",
            "daily_budget": "12", "currency": "USD", "observed_spend": "10",
            "observed_at": "2026-12-10T10:00:00Z", "limit": "100", "reserved": "0",
            "tolerance_seconds": 31536000, "policy_revision": "p1", "current_policy_revision": "p1",
            "authorization_ref": "approval-1", "native_limit_verified": True,
            "execute_external": False, "idempotency_key": "ads-budget-prep-1",
        }, headers=operator)
        assert prepared.status_code == 201, prepared.text
        assert prepared.json()["status"] == "eligible_for_review"
        assert prepared.json()["external_mutation"] is False
        blocked = client.post("/api/ads/campaigns/budget", json={
            "context": scope, "campaign_id": "camp-1", "current_budget": "10",
            "daily_budget": "12", "currency": "USD", "observed_spend": "10",
            "observed_at": "2026-12-10T10:00:00Z", "limit": "100", "reserved": "0",
            "tolerance_seconds": 31536000, "policy_revision": "p1", "current_policy_revision": "p1",
            "authorization_ref": "approval-1", "native_limit_verified": True,
            "execute_external": True, "idempotency_key": "ads-budget-exec-1",
        }, headers=operator)
        assert blocked.status_code == 403


@pytest.mark.integration
def test_runtime_governance_postgres_rls_roundtrip():
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": f"pg-gov-{uuid4()}", "account_id": "acct-pg-gov", "marketplace_id": "ATVPDKIKX0DER"}
    os.environ.update({
        "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
        "AMAZON_SP_API_SELLER_ID": scope["account_id"],
        "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
        "AUTHORITY_ADMIN_TOKEN": "pg-gov-admin",
        "AUTHORITY_ADMIN_OPERATIONS": scope["operation_id"],
        "AUTHORITY_ADMIN_ACCOUNTS": scope["account_id"],
        "AUTHORITY_ADMIN_MARKETPLACES": scope["marketplace_id"],
    })
    with PostgresPersistence(dsn) as db:
        db.migrate()
        app = create_app(WorkerPlatform(db))
        headers = {"Authorization": "Bearer pg-gov-admin"}
        with TestClient(app) as client:
            job = client.post("/api/agents/jobs", json={
                "context": scope, "specialty": "catalog", "payload": {"sku": "PG-SKU"},
            }, headers=headers).json()
            done = client.post(f"/api/agents/jobs/{job['id']}/run", json={
                "context": scope, "expected_version": job["version"],
            }, headers=headers).json()
            assert done["usage_event_id"] is not None
            grant = client.post("/api/access/grants", json={
                "context": scope, "user_id": "pg-user", "display_name": "PG User", "role": "operator",
            }, headers=headers).json()
            assert client.get("/api/dashboard", params=scope, headers={"Authorization": f"Bearer {grant['issued_token_once']}"}).status_code == 200
            assert client.get("/api/cases", params=scope, headers={"Authorization": f"Bearer {grant['issued_token_once']}"}).status_code == 200
            rule = client.post("/api/autonomy/rules", json={
                "context": scope, "rule_ref": "pg-rule", "action_class": "price", "min_amount": "1", "max_amount": "10", "currency": "USD",
            }, headers=headers).json()
            assert rule["status"] == "active"
            sweep = client.post("/api/ops/retention/sweep", json={"context": scope, "dry_run": True}, headers=headers).json()
            assert sweep["audit_events_preserved"] is True
