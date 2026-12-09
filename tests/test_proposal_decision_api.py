"""HTTP review outcomes for proposal rejection and requested changes."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.approval_service import canonical_payload_hash
from team_amazon.persistence import PostgresPersistence


@pytest.mark.integration
def test_reject_and_request_changes_are_version_bound_and_idempotent():
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    dsn = cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "decision-api-" + str(uuid4()), "account_id": "decision-account", "marketplace_id": "decision-market"}
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"], "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"], "AUTHORITY_OPERATOR_TOKEN": "decision-operator-token", "AUTHORITY_REVIEWER_TOKEN": "decision-reviewer-token", "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"], "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"], "AUTHORITY_REVIEWER_OPERATIONS": scope["operation_id"], "AUTHORITY_REVIEWER_ACCOUNTS": scope["account_id"], "AUTHORITY_REVIEWER_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    operator = {"Authorization": "Bearer decision-operator-token"}
    reviewer = {"Authorization": "Bearer decision-reviewer-token"}
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            case = client.post("/api/cases", json={"context": scope, "report": "listing", "hypothesis": "facts"}, headers=operator).json()
            original_payload = {"title": "Original"}
            original = client.post("/api/proposals", json={"context": scope, "case_id": case["id"], "offer_id": "product-1", "desired": original_payload}, headers=operator).json()
            evidence = db.create_evidence(scope, source_type="text/plain", source_ref="facts.txt", checksum="facts-decision-1", classification="operator", observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc))
            attached = client.post(f"/api/proposals/{original['id']}/attachments", json={"context": scope, "revision_id": 1, "evidence_ids": [evidence["id"]]}, headers=operator)
            assert attached.status_code == 200 and attached.json()["attached_count"] == 1
            listed_attachments = client.get(f"/api/proposals/{original['id']}/attachments", params={**scope, "revision_id": 1}, headers=operator)
            assert listed_attachments.status_code == 200 and listed_attachments.json()["items"][0]["evidence_id"] == evidence["id"]
            reject_body = {"context": scope, "revision_id": "1", "payload_hash": canonical_payload_hash(original_payload), "reason": "The evidence does not support this change.", "idempotency_key": "reject-once"}
            rejected = client.post(f"/api/proposals/{original['id']}/reject", json=reject_body, headers=reviewer)
            assert rejected.status_code == 200, rejected.text
            assert rejected.json()["decision"] == "rejected"
            repeated = client.post(f"/api/proposals/{original['id']}/reject", json={**reject_body, "reason": "Different wording"}, headers=reviewer)
            assert repeated.status_code == 200 and repeated.json()["id"] == rejected.json()["id"]
            revised = client.post(f"/api/proposals/{original['id']}/revision", json={"context": scope, "expected_revision": 1, "desired": {"title": "Needs changes"}, "idempotency_key": "changes-revision"}, headers=operator).json()
            changes = client.post(f"/api/proposals/{revised['id']}/request-changes", json={"context": scope, "revision_id": "2", "payload_hash": revised["payload_hash"], "reason": "Please add the missing factual basis.", "idempotency_key": "changes-once"}, headers=reviewer)
            assert changes.status_code == 200, changes.text
            assert changes.json()["decision"] == "changes_requested"
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.idempotency_keys WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.approval_decisions WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.proposal_evidence_refs WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.proposals WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.cases WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
