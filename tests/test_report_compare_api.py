"""HTTP contract for context-bound report comparison."""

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
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    return cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")


@pytest.mark.integration
def test_report_compare_rechecks_evidence_scope_and_currency_limits():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "report-compare-" + str(uuid4()), "account_id": "report-account", "marketplace_id": "report-market"}
    token = "report-compare-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
        "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
        "AUTHORITY_OPERATOR_TOKEN": token, "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
        "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    now = datetime.now(timezone.utc)
    try:
        with db:
            db.migrate()
            first = db.create_evidence(scope, source_type="manual:report", source_ref="baseline",
                checksum="a" * 64, classification="report", observed_at=now, collected_at=now, metadata={})
            second = db.create_evidence(scope, source_type="manual:report", source_ref="current",
                checksum="b" * 64, classification="report", observed_at=now, collected_at=now, metadata={})
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": f"Bearer {token}"}
            body = {"context": scope, "report_id": "compare-1",
                "period": {"from": "2026-12-01", "to": "2026-12-14"},
                "baseline": {"metric_id": "orders", "scope": "report-account/report-market", "period": "2026-12-01/2026-12-07", "source_ref": "baseline", "observed_at": "2026-12-09T10:00:00Z", "status": "available", "currency": "BRL", "value": 10, "evidence_refs": [first["id"]]},
                "current": {"metric_id": "orders", "scope": "report-account/report-market", "period": "2026-12-08/2026-12-14", "source_ref": "current", "observed_at": "2026-12-09T10:00:00Z", "status": "available", "currency": "BRL", "value": 12, "evidence_refs": [second["id"]]},
                "metric_ref": "orders", "confounders": [], "evidence_refs": [first["id"], second["id"]]}
            response = client.post("/api/reports/compare", json=body, headers=headers)
            assert response.status_code == 200, response.text
            assert response.json()["status"] == "ready" and response.json()["causal_claim"] is False
            unknown = client.post("/api/reports/compare", json={**body, "evidence_refs": [str(uuid4())]}, headers=headers)
            assert unknown.status_code == 403
            mismatch = client.post("/api/reports/compare", json={**body,
                "current": {**body["current"], "currency": "USD"}}, headers=headers)
            assert mismatch.status_code == 200 and mismatch.json()["status"] == "inconclusive"
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
