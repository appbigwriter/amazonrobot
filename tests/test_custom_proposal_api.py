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
def test_custom_proposal_prepare_revision_approval_history_roundtrip():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "custom-proposal-" + str(uuid4()),
             "account_id": "custom-proposal-account", "marketplace_id": "A2Q3Y263D00KWC"}
    operator_token = "custom-proposal-operator-token"
    reviewer_token = "custom-proposal-reviewer-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
                       "AMAZON_SP_API_SELLER_ID": scope["account_id"],
                       "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
                       "AUTHORITY_OPERATOR_TOKEN": operator_token,
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"],
                       "AUTHORITY_REVIEWER_TOKEN": reviewer_token,
                       "AUTHORITY_REVIEWER_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_REVIEWER_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_REVIEWER_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    now = datetime.now(timezone.utc)
    product_id = None
    try:
        with db:
            assert set(db.migrate()).issubset({"001_custom_amazonrobot.sql", "002_onboarding_sessions.sql", "003_runtime_governance.sql", "004_conceptual_domain.sql"})
            product = db.create_product(scope, name="Custom proposal product", sku="CUSTOM-PROPOSAL-" + str(uuid4()))
            product_id = product["id"]
            costs = db.create_evidence(
                scope, source_type="manual:costs", source_ref="costs-check",
                checksum="custom-proposal-costs-" + str(uuid4()), classification="manual",
                observed_at=now, collected_at=now, metadata={})
            logistics = db.create_evidence(
                scope, source_type="manual:logistics", source_ref="logistics-check",
                checksum="custom-proposal-logistics-" + str(uuid4()), classification="manual",
                observed_at=now, collected_at=now, metadata={})
        proposal_id = "custom-proposal-db-1"
        body = {"context": scope, "proposal_id": proposal_id, "model_version": "custom-model-v1",
                "options": [{"id": "text", "kind": "text", "label": "Texto", "required": True,
                             "constraints": {"max_length": 20}, "fabricable": True,
                             "additional_cost": "2", "lead_time": "1d"}],
                "pricing_rules": [{"ref": "custom-price-v1"}], "production_handoff": "internal-review",
                "captured": {"text": "hello"}, "production": {"text": "hello"},
                "costs_validated": True, "logistics_validated": True,
                "cost_evidence_refs": [costs["id"]], "logistics_evidence_refs": [logistics["id"]],
                "rule_version": "custom-rule-v1", "idempotency_key": "custom-proposal-db-once"}
        with TestClient(create_app(WorkerPlatform(db))) as client:
            operator = {"Authorization": f"Bearer {operator_token}"}
            reviewer = {"Authorization": f"Bearer {reviewer_token}"}
            prepared = client.post(f"/api/products/{product_id}/custom/proposals",
                                   json=body, headers=operator)
            assert prepared.status_code == 201, prepared.text
            assert prepared.json()["revision"] == 1
            replay = client.post(f"/api/products/{product_id}/custom/proposals",
                                 json=body, headers=operator)
            assert replay.status_code == 201, replay.text
            assert replay.json()["evidence_id"] == prepared.json()["evidence_id"]
            revised = client.post(f"/api/products/{product_id}/custom/proposals/{proposal_id}/revision",
                                  json={"context": scope, "expected_revision": 1,
                                        "production_spec": {"text": "updated"},
                                        "rule_version": "custom-rule-v2"}, headers=operator)
            assert revised.status_code == 200, revised.text
            assert revised.json()["revision"] == 2
            stale_revision = client.post(f"/api/products/{product_id}/custom/proposals/{proposal_id}/revision",
                                         json={"context": scope, "expected_revision": 1,
                                               "production_spec": {"text": "stale"}}, headers=operator)
            assert stale_revision.status_code == 400, stale_revision.text
            stale_approval = client.post(f"/api/products/{product_id}/custom/proposals/{proposal_id}/approve",
                                         json={"context": scope, "expected_revision": 1,
                                               "authorization_ref": "human-review-stale"}, headers=reviewer)
            assert stale_approval.status_code == 400, stale_approval.text
            approved = client.post(f"/api/products/{product_id}/custom/proposals/{proposal_id}/approve",
                                   json={"context": scope, "expected_revision": 2,
                                         "authorization_ref": "human-review-db-1",
                                         "idempotency_key": "custom-approval-db-once"}, headers=reviewer)
            assert approved.status_code == 200, approved.text
            assert approved.json()["status"] == "approved"
            assert approved.json()["external_mutation"] == "not_executed"
            approval_replay = client.post(f"/api/products/{product_id}/custom/proposals/{proposal_id}/approve",
                                          json={"context": scope, "expected_revision": 2,
                                                "authorization_ref": "human-review-db-1",
                                                "idempotency_key": "custom-approval-db-once"}, headers=reviewer)
            assert approval_replay.status_code == 200, approval_replay.text
            assert approval_replay.json()["evidence_id"] == approved.json()["evidence_id"]
            history = client.get(f"/api/products/{product_id}/custom/proposals/{proposal_id}/history",
                                 params=scope, headers=operator)
            assert history.status_code == 200, history.text
            assert [item["revision"] for item in history.json()["items"][:3]] == [1, 2, 3]
            assert history.json()["external_mutation"] == "not_executed"
            foreign = client.get(f"/api/products/{product_id}/custom/proposals/{proposal_id}/history",
                                 params={**scope, "account_id": "foreign-account"}, headers=operator)
            assert foreign.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                for table in ("audit_events", "evidences", "products"):
                    cur.execute(f"DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s",
                                (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
