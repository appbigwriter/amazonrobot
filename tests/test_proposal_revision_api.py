"""HTTP contract for immutable proposal revisions."""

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


@pytest.mark.integration
def test_proposal_revision_route_is_idempotent_and_context_bound():
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    dsn = cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "proposal-api-" + str(uuid4()), "account_id": "proposal-api-account", "marketplace_id": "proposal-api-market"}
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"], "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"], "AUTHORITY_OPERATOR_TOKEN": "proposal-api-token", "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"], "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer proposal-api-token"}
            case_response = client.post("/api/cases", json={"context": scope, "report": "listing", "hypothesis": "facts"}, headers=headers)
            assert case_response.status_code == 201, case_response.text
            case_id = case_response.json()["id"]
            proposal_response = client.post("/api/proposals", json={"context": scope, "case_id": case_id, "offer_id": "product-1", "desired": {"title": "Original"}}, headers=headers)
            assert proposal_response.status_code == 201, proposal_response.text
            proposal_id = proposal_response.json()["id"]
            path = f"/api/proposals/{proposal_id}/revision"
            first = client.post(path, json={"context": scope, "expected_revision": 1, "desired": {"title": "Updated"}, "idempotency_key": "revision-api"}, headers=headers)
            assert first.status_code == 201, first.text
            revision = first.json()
            assert revision["revision"] == 2 and revision["supersedes_id"] == proposal_id
            repeated = client.post(path, json={"context": scope, "expected_revision": 1, "desired": {"title": "Different"}, "idempotency_key": "revision-api"}, headers=headers)
            assert repeated.status_code == 201 and repeated.json()["id"] == revision["id"]
            stale = client.post(path, json={"context": scope, "expected_revision": 1, "desired": {"title": "Stale"}, "idempotency_key": "revision-api-stale"}, headers=headers)
            assert stale.status_code == 409
            foreign = client.post(path, json={"context": {**scope, "account_id": "foreign-account"}, "expected_revision": 1, "desired": {"title": "Foreign"}, "idempotency_key": "revision-foreign"}, headers=headers)
            assert foreign.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.idempotency_keys WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.approval_decisions WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.proposals WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.cases WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
