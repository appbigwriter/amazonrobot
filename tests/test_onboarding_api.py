from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import ConflictError
from team_amazon.persistence import PostgresPersistence


def _setup_auth(monkeypatch, scope: dict[str, str]) -> dict[str, str]:
    monkeypatch.setenv("CONTROL_TOWER_PROJECT_ID", scope["operation_id"])
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", scope["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_TOKEN", "onb-operator")
    monkeypatch.setenv("AUTHORITY_OPERATOR_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_TOKEN", "onb-viewer")
    monkeypatch.setenv("AUTHORITY_VIEWER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_MARKETPLACES", scope["marketplace_id"])
    return {"Authorization": "Bearer onb-operator"}


class _FakeOnboardingDB:
    def __init__(self, scope: dict[str, str]):
        self.scope = scope
        self.session_row: dict | None = None
        self.products: dict[str, dict] = {
            "prod-1": {
                "id": "prod-1",
                "operation_id": scope["operation_id"],
                "account_id": scope["account_id"],
                "marketplace_id": scope["marketplace_id"],
                "name": "Produto Piloto",
                "asin": "B000PILOT",
                "sku": "SKU-PILOT",
                "currency": "USD",
                "attributes": {"material": "aluminio"},
                "observed": {"summaries": [{"marketplaceId": scope["marketplace_id"], "status": ["DISCOVERABLE"]}]},
                "archived": False,
                "version": 1,
                "created_at": "2026-12-09T00:00:00Z",
                "updated_at": "2026-12-09T00:00:00Z",
            }
        }
        self.audits: list[dict] = []
        self.evidences: list[dict] = []

    def get_onboarding_session(self, context, *, session_id: str = "default"):
        return self.session_row

    def save_onboarding_session(self, context, *, session_id: str = "default", state, expected_revision, actor_id: str):
        if expected_revision is None:
            if self.session_row is not None:
                raise ConflictError("Sessão já iniciada.")
        elif self.session_row is None or self.session_row["revision"] != expected_revision:
            raise ConflictError("Conflito de revisão.")
        self.session_row = {
            "operation_id": context.operation_id,
            "account_id": context.account_id,
            "marketplace_id": context.marketplace_id,
            "session_id": session_id,
            "state": state,
            "revision": state["revision"],
            "status": state["status"],
            "updated_by": actor_id,
        }
        return self.session_row

    def get_product(self, context, product_id: str):
        return self.products.get(str(product_id))

    def list_products(self, context, *, include_archived: bool = False):
        return list(self.products.values())

    def append_audit(self, context, **kwargs):
        self.audits.append({"id": str(uuid4()), "occurred_at": "2026-12-09T00:01:00Z", **kwargs})
        return self.audits[-1]

    def dashboard_snapshot(self, context):
        return {
            "products": list(self.products.values()),
            "cases": [{"id": "case-1", "status": "investigating", "hypothesis": "Verificar título", "verified": False}],
            "tasks": [{"id": "task-1", "case_id": "case-1", "title": "Revisar dimensões", "assignee": "operator", "status": "todo"}],
            "proposals": [{"id": "prop-1", "case_id": "case-1", "offer_ref": "prod-1", "revision": 1, "payload": {}, "status": "draft"}],
            "evidences": self.evidences,
        }

    def list_audit(self, context, **kwargs):
        return list(self.audits)

    def list_executions(self, context, **kwargs):
        return []


def test_onboarding_and_dossier_http_contract(monkeypatch):
    scope = {"operation_id": "op-onb", "account_id": "acct-onb", "marketplace_id": "ATVPDKIKX0DER"}
    operator = _setup_auth(monkeypatch, scope)
    viewer = {"Authorization": "Bearer onb-viewer"}
    fake_db = _FakeOnboardingDB(scope)
    platform = WorkerPlatform(fake_db)  # type: ignore[arg-type]

    with TestClient(create_app(platform)) as client:
        # Viewer can read onboarding without mutating, cannot answer
        initial = client.get("/api/onboarding", params=scope, headers=viewer)
        assert initial.status_code == 200
        assert initial.json()["persisted"] is False
        assert initial.json()["session"]["revision"] == 1
        assert client.post("/api/onboarding/answer", json={
            "context": scope, "field": "objective", "value": "Aumentar visitas",
            "source_type": "provided", "source_ref": "form", "expected_revision": 1,
        }, headers=viewer).status_code == 403

        # Save objective -> rev 2
        ans1 = client.post("/api/onboarding/answer", json={
            "context": scope, "field": "objective", "value": "Investigar baixa visibilidade",
            "source_type": "provided", "source_ref": "form-1", "expected_revision": 1,
        }, headers=operator)
        assert ans1.status_code == 200 and ans1.json()["session"]["revision"] == 2

        # Stale revision returns 409
        stale = client.post("/api/onboarding/answer", json={
            "context": scope, "field": "brand", "value": "Marca X",
            "source_type": "provided", "source_ref": "form-1", "expected_revision": 1,
        }, headers=operator)
        assert stale.status_code == 409

        # Contradiction creates resolution question and clears after resolve
        ans2 = client.post("/api/onboarding/answer", json={
            "context": scope, "field": "objective", "value": "Expandir Ads",
            "source_type": "observed", "source_ref": "relatorio-1", "expected_revision": 2,
        }, headers=operator)
        assert ans2.status_code == 200
        assert any(q["purpose"] == "resolve_contradiction" for q in ans2.json()["questions"]["questions"])

        resolved = client.post("/api/onboarding/resolve", json={
            "context": scope, "field": "objective", "value": "Investigar baixa visibilidade",
            "source_type": "provided", "source_ref": "form-1", "expected_revision": 3,
        }, headers=operator)
        assert resolved.status_code == 200
        assert resolved.json()["session"]["contradictions"] == []

        # Map product and source, then prepare diagnostic
        mapped_prod = client.post("/api/onboarding/products", json={
            "context": scope, "product_id": "prod-1", "source_ref": "catalog:prod-1", "expected_revision": 4,
        }, headers=operator)
        assert mapped_prod.status_code == 200 and mapped_prod.json()["session"]["revision"] == 5

        mapped_src = client.post("/api/onboarding/sources", json={
            "context": scope, "source_ref": "amazon:listings-items", "mode": "observed",
            "label": "Amazon SP-API Read", "status": "available", "expected_revision": 5,
        }, headers=operator)
        assert mapped_src.status_code == 200 and mapped_src.json()["questions"]["status"] == "complete"

        prepared = client.post("/api/onboarding/prepare-diagnostic", json={
            "context": scope, "command_id": "cmd-onb-1", "expected_revision": 6,
        }, headers=operator)
        assert prepared.status_code == 200
        assert prepared.json()["prepared_diagnostic"]["status"] == "ready_to_start"
        assert prepared.json()["session"]["status"] == "ready_to_start"

        # Product dossier includes plan, cases, and honest module readiness.
        dossier_resp = client.get("/api/products/prod-1/dossier", params=scope, headers=viewer)
        assert dossier_resp.status_code == 200
        dossier = dossier_resp.json()
        assert dossier["plan"]["next_action"] == "Revisar dimensões"
        assert dossier["cases"][0]["case_id"] == "case-1"
        assert dossier["modules"]["listing"]["state"] == "available"
        assert dossier["modules"]["ads"]["state"] == "waiting_data"
        assert dossier["modules"]["ads"]["explanation"] == "ads_limited_test_or_exposure_pending"


@pytest.mark.integration
def test_onboarding_and_dossier_postgres_roundtrip(monkeypatch):
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    dsn = cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "onb-int-" + str(uuid4()), "account_id": "onb-acct", "marketplace_id": "ATVPDKIKX0DER"}
    operator = _setup_auth(monkeypatch, scope)
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            created = client.post("/api/products", json={"context": scope, "name": "Produto DB", "sku": "SKU-DB"}, headers=operator)
            assert created.status_code == 201
            prod_id = created.json()["id"]
            ans = client.post("/api/onboarding/answer", json={
                "context": scope, "field": "objective", "value": "Diagnosticar DB",
                "source_type": "provided", "source_ref": "ui", "expected_revision": 1,
            }, headers=operator)
            assert ans.status_code == 200 and ans.json()["session"]["revision"] == 2
            # Restart persistence to prove DB persistence
            reloaded = TestClient(create_app(WorkerPlatform(PostgresPersistence(dsn))))
            with reloaded:
                got = reloaded.get("/api/onboarding", params=scope, headers=operator)
                assert got.status_code == 200 and got.json()["persisted"] is True
                assert got.json()["session"]["revision"] == 2
                dossier = reloaded.get(f"/api/products/{prod_id}/dossier", params=scope, headers=operator)
                assert dossier.status_code == 200
                assert dossier.json()["modules"]["custom"]["state"] == "waiting_data"
    finally:
        with PostgresPersistence(dsn) as cleanup:
            with cleanup._scoped(scope) as cur:
                for table in ("audit_events", "onboarding_sessions", "idempotency_keys", "products"):
                    cur.execute(f"DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s", (scope["operation_id"],))
