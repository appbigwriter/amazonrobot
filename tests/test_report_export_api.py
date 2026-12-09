"""HTTP contract for authorized, expiring report exports."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    return cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")


@pytest.mark.integration
def test_report_export_reapplies_scope_expiry_idempotency_and_redaction():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "report-export-" + str(uuid4()), "account_id": "export-account", "marketplace_id": "export-market"}
    token = "report-export-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
        "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
        "AUTHORITY_OPERATOR_TOKEN": token, "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
        "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    report = {"report_id": "report-1", "context": scope,
              "period": {"from": "2026-12-01", "to": "2026-12-07"},
              "coverage": "partial", "warnings": ["source delayed"],
              "api_token": "do-not-export"}
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": f"Bearer {token}"}
            created = client.post("/api/exports/reports", json={"context": scope, "report": report,
                "ttl_seconds": 300, "idempotency_key": "report-export-once"}, headers=headers)
            assert created.status_code == 201, created.text
            export = created.json()
            assert export["kind"] == "reports" and export["payload"]["schema"] == "team_amazon.report_export.v1"
            assert export["payload"]["report"]["api_token"] == "[REDACTED]"
            repeated = client.post("/api/exports/reports", json={"context": scope,
                "report": report, "ttl_seconds": 300,
                "idempotency_key": "report-export-once"}, headers=headers)
            assert repeated.status_code == 201 and repeated.json()["id"] == export["id"]
            changed = client.post("/api/exports/reports", json={"context": scope,
                "report": {**report, "warnings": ["changed"]}, "ttl_seconds": 300,
                "idempotency_key": "report-export-once"}, headers=headers)
            assert changed.status_code == 400
            downloaded = client.get(f"/api/exports/{export['id']}", params=scope, headers=headers)
            assert downloaded.status_code == 200 and downloaded.headers["cache-control"] == "no-store, max-age=0"
            with db:
                audit = db.list_audit(scope)
            assert any(event["action"] == "export:download" and event["object_id"] == export["id"]
                       for event in audit)
            metadata = client.get(f"/api/exports/{export['id']}/metadata", params=scope, headers=headers)
            assert metadata.status_code == 200 and metadata.json()["schema"] == "team_amazon.report_export.v1"
            foreign = client.get(f"/api/exports/{export['id']}", params={**scope, "account_id": "foreign-account"}, headers=headers)
            assert foreign.status_code == 403
            with db:
                with db._scoped(scope) as cur:
                    cur.execute("UPDATE custom_amazonrobot.export_jobs SET expires_at=now()-interval '1 second' WHERE id=%s", (export["id"],))
            expired = client.get(f"/api/exports/{export['id']}", params=scope, headers=headers)
            assert expired.status_code == 410
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.export_jobs WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
