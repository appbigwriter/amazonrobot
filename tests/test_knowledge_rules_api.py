"""HTTP contract for contextual rule registration and revision."""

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
def test_knowledge_rule_routes_are_auth_context_bound_and_versioned():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "rules-api-" + str(uuid4()), "account_id": "rules-api-account", "marketplace_id": "rules-api-market"}
    token = "rules-api-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
        "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
        "AUTHORITY_OPERATOR_TOKEN": token, "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
        "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": f"Bearer {token}"}
            payload = {"context": scope, "rule_ref": "rule-api", "source_ref": "doc-api",
                "source_kind": "official", "consulted_at": "2026-12-09T10:00:00Z",
                "scope": {"marketplace_ids": [scope["marketplace_id"]]}, "status": "reviewed",
                "summary": "Keep the exception explicit.", "support_refs": ["e-api"],
                "affected_decisions": ["case-api"], "idempotency_key": "create-api"}
            created = client.post("/api/rules", json=payload, headers=headers)
            assert created.status_code == 201, created.text
            rule = created.json()
            assert rule["version"] == "v1" and rule["execution_effect"] is False
            listed = client.get("/api/rules", params=scope, headers=headers)
            assert listed.status_code == 200 and listed.json()["items"][0]["rule_id"] == "rule-api"
            revised = client.post(f"/api/rules/{rule['id']}/revision", json={k: v for k, v in {**payload,
                "expected_revision": 1, "summary": "Updated and still evidence-backed.",
                "idempotency_key": "revision-api", "source_ref": "doc-api-v2", "support_refs": ["e-api-v2"]}.items() if k != "rule_ref"}, headers=headers)
            assert revised.status_code == 201, revised.text
            assert revised.json()["version"] == "v2" and revised.json()["reassessment_required"] is True
            retired = client.post(f"/api/rules/{revised.json()['id']}/retire",
                                  json={"context": scope, "expected_revision": 2}, headers=headers)
            assert retired.status_code == 200, retired.text
            assert retired.json()["status"] == "retired"
            foreign = client.get("/api/rules", params={**scope, "account_id": "foreign-account"}, headers=headers)
            assert foreign.status_code == 403
            no_auth = client.get("/api/rules", params=scope)
            assert no_auth.status_code == 401
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.knowledge_rules WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
