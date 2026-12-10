from __future__ import annotations

import base64
from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from tests.test_browser_e2e import InMemoryE2EDB


class _InMemoryWithRulesDB(InMemoryE2EDB):
    def __init__(self) -> None:
        super().__init__()
        self.rules: list[dict] = []

    def list_knowledge_rules(self, context, *, rule_ref=None, status=None, latest_only=True):
        scope = self._scope(context)
        items = [r for r in self.rules if self._scope(r) == scope]
        if rule_ref:
            items = [r for r in items if r["rule_ref"] == rule_ref]
        if status:
            items = [r for r in items if r["status"] == status]
        return items

    def create_knowledge_rule(self, context, **kwargs):
        op, acc, mkt = self._scope(context)
        row = {
            "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
            "rule_ref": kwargs["rule_ref"], "revision": 1, "source_ref": kwargs.get("source_ref"),
            "source_kind": kwargs["source_kind"], "consulted_at": kwargs["consulted_at"].isoformat(),
            "scope": kwargs.get("scope", {}), "status": kwargs["status"],
            "summary": kwargs["summary"], "support_refs": kwargs.get("support_refs", []),
            "affected_decisions": kwargs.get("affected_decisions", []),
            "created_by": kwargs["actor_id"], "version": 1,
        }
        self.rules.append(row)
        return row


def _setup_auth(monkeypatch, scope):
    monkeypatch.setenv("CONTROL_TOWER_PROJECT_ID", scope["operation_id"])
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", scope["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_TOKEN", "gap-op")
    monkeypatch.setenv("AUTHORITY_OPERATOR_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_TOKEN", "gap-view")
    monkeypatch.setenv("AUTHORITY_VIEWER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_VIEWER_MARKETPLACES", scope["marketplace_id"])
    return {"Authorization": "Bearer gap-op"}, {"Authorization": "Bearer gap-view"}


def test_rules_in_diagnostic_task_reassign_and_evidence_upload_download(monkeypatch):
    scope = {"operation_id": "op-gap", "account_id": "acct-gap", "marketplace_id": "ATVPDKIKX0DER"}
    operator, viewer = _setup_auth(monkeypatch, scope)
    db = _InMemoryWithRulesDB()
    app = create_app(WorkerPlatform(db))  # type: ignore[arg-type]

    with TestClient(app) as client:
        # 1. Rules created and surfaced in diagnose_product
        r1 = client.post("/api/rules", json={
            "context": scope, "rule_ref": "amazon-us:title-policy", "source_kind": "official",
            "consulted_at": "2026-12-09T10:00:00Z", "status": "reviewed",
            "summary": "Títulos não podem conter alegações promocionais.",
        }, headers=operator)
        assert r1.status_code == 201
        r2 = client.post("/api/rules", json={
            "context": scope, "rule_ref": "amazon-us:old-rule", "source_kind": "business",
            "consulted_at": "2026-12-01T10:00:00Z", "status": "stale",
            "summary": "Regra antiga pendente de revisão.",
        }, headers=operator)
        assert r2.status_code == 201

        prod = client.post("/api/products", json={"context": scope, "name": "Prod Gap", "sku": "SKU-GAP"}, headers=operator)
        assert prod.status_code == 201
        prod_id = prod.json()["id"]

        diag = client.post("/api/diagnostics/run", json={
            "context": scope, "specialty": "orchestrator", "command_id": "cmd-gap-1",
            "payload": {"product_id": prod_id, "objective": "Investigar visibilidade"},
        }, headers=operator)
        assert diag.status_code == 200
        body = diag.json()
        assert any("amazon-us:title-policy" in f for f in body["facts"])
        assert any("amazon-us:old-rule" in m for m in body["missing_data"])

        # 2. Task reassignment with optimistic version and viewer denial
        task = body["tasks"][0]
        assert client.post(f"/api/tasks/{task['id']}/reassign", json={
            "context": scope, "assignee": "catalog-specialist", "expected_version": task["version"],
        }, headers=viewer).status_code == 403
        reassigned = client.post(f"/api/tasks/{task['id']}/reassign", json={
            "context": scope, "assignee": "catalog-specialist", "expected_version": task["version"],
        }, headers=operator)
        assert reassigned.status_code == 200
        assert reassigned.json()["assignee"] == "catalog-specialist"
        assert reassigned.json()["version"] == task["version"] + 1
        assert client.post(f"/api/tasks/{task['id']}/reassign", json={
            "context": scope, "assignee": "other", "expected_version": task["version"],
        }, headers=operator).status_code == 409

        # 3. Evidence upload and authorized download (disallowed type rejected, quarantined blocked)
        bad = client.post("/api/evidences/upload", json={
            "context": scope, "filename": "script.exe", "content_type": "application/x-msdownload",
            "content_base64": base64.b64encode(b"MZ").decode(),
        }, headers=operator)
        assert bad.status_code == 400

        raw_csv = b"sku,sessions\nSKU-GAP,12\n"
        up = client.post("/api/evidences/upload", json={
            "context": scope, "filename": "relatorio.csv", "content_type": "text/csv",
            "content_base64": base64.b64encode(raw_csv).decode(), "case_id": body["case_id"],
        }, headers=operator)
        assert up.status_code == 201
        ev_id = up.json()["id"]
        assert "content_base64" not in up.json().get("metadata", {})

        dl = client.get(f"/api/evidences/{ev_id}/download", params=scope, headers=viewer)
        assert dl.status_code == 200
        assert dl.content == raw_csv
        assert dl.headers["x-content-type-options"] == "nosniff"
        assert "attachment;" in dl.headers["content-disposition"]

        # Quarantine blocks download with 403
        db.evidences[-1]["status"] = "quarantined"
        blocked_dl = client.get(f"/api/evidences/{ev_id}/download", params=scope, headers=viewer)
        assert blocked_dl.status_code == 403
