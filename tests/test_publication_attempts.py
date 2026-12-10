"""Persisted assisted publication attempts and reconciliation."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import ConflictError, DomainError
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    return cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")


@pytest.mark.integration
def test_publication_attempt_is_approved_idempotent_scoped_and_reconciled():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "publication-test-" + str(uuid4()), "account_id": "publication-account", "marketplace_id": "publication-market"}
    foreign = {**scope, "account_id": "foreign-account"}
    db = PostgresPersistence(dsn)
    payload = {"title": "Approved listing", "bullet_points": ["fact"]}
    try:
        with db:
            db.migrate()
            case = db.create_case(scope, report="publish", hypothesis="approved", idempotency_key="publication-case")
            proposal = db.create_proposal(scope, case_id=case["id"], offer_ref="product-1", revision=1, payload=payload, idempotency_key="publication-proposal")
            db.record_approval(scope, proposal["id"], revision=1, payload=payload, actor_id="reviewer-1", decision="approved", reason="reviewed", idempotency_key="publication-approval")
            prepared = db.prepare_publication_attempt(scope, proposal_id=proposal["id"], revision=1, payload=payload, idempotency_key="attempt-once", actor_id="operator-1")
            repeated = db.prepare_publication_attempt(scope, proposal_id=proposal["id"], revision=1, payload=payload, idempotency_key="attempt-once", actor_id="operator-1")
            assert repeated["id"] == prepared["id"]
            with pytest.raises(DomainError, match="conteúdo"):
                db.prepare_publication_attempt(scope, proposal_id=proposal["id"], revision=1, payload={"title": "changed"}, idempotency_key="attempt-once", actor_id="operator-1")
            assert db.get_publication_attempt(foreign, prepared["id"]) is None
            sent = db.send_publication_attempt(scope, prepared["id"], expected_version=1, idempotency_key="send-once")
            assert sent["status"] == "sent_assisted" and sent["version"] == 2
            assert db.send_publication_attempt(scope, prepared["id"], expected_version=1, idempotency_key="send-once")["id"] == prepared["id"]
            unknown = db.reconcile_publication_attempt(scope, prepared["id"], expected_version=2, outcome="unknown", verification={"source": "operator"})
            assert unknown["status"] == "unknown" and unknown["version"] == 3
            with pytest.raises(ConflictError):
                db.reconcile_publication_attempt(scope, prepared["id"], expected_version=2, outcome="failed")
            confirmed = db.reconcile_publication_attempt(scope, prepared["id"], expected_version=3, outcome="confirmed", external_reference="provider-ref", verification={"checked": True})
            assert confirmed["status"] == "confirmed" and confirmed["external_reference"] == "provider-ref"

            os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"], "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"], "AUTHORITY_OPERATOR_TOKEN": "publication-api-token", "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"], "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
            with TestClient(create_app(WorkerPlatform(db))) as client:
                headers = {"Authorization": "Bearer publication-api-token"}
                listed = client.get("/api/publications", params=scope, headers=headers)
                assert listed.status_code == 200 and listed.json()["items"][0]["status"] == "confirmed"
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.publication_attempts WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.idempotency_keys WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.approval_decisions WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.proposals WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.cases WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_external_publication_rechecks_revocation_before_connector(monkeypatch):
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "publication-recheck-" + str(uuid4()), "account_id": "publication-account", "marketplace_id": "publication-market"}
    db = PostgresPersistence(dsn)
    calls: list[bool] = []
    class Provider:
        def __init__(self): pass
        def submit_listing_patch(self, **_kwargs):
            calls.append(True)
            return {"status": "submitted", "provider_reference": "should-not-happen"}
    monkeypatch.setattr("team_amazon.api_service.SpApiListingsWriteClient", Provider)
    monkeypatch.setenv("DATABASE_URL", dsn)
    monkeypatch.setenv("CONTROL_TOWER_PROJECT_ID", scope["operation_id"])
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", scope["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_TOKEN", "publication-execute")
    monkeypatch.setenv("AUTHORITY_OPERATOR_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_REVIEWER_TOKEN", "publication-reviewer")
    monkeypatch.setenv("AUTHORITY_REVIEWER_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_REVIEWER_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_REVIEWER_MARKETPLACES", scope["marketplace_id"])
    try:
        with db:
            db.migrate()
            case = db.create_case(scope, report="publish", hypothesis="recheck", idempotency_key="recheck-case")
            payload = {"sku": "SKU-RECHECK", "sp_api_payload": {"productType": "PRODUCT", "patches": []}}
            proposal = db.create_proposal(scope, case_id=case["id"], offer_ref="product-recheck", revision=1, payload=payload, idempotency_key="recheck-proposal")
            db.record_approval(scope, proposal["id"], revision=1, payload=payload, actor_id="reviewer", decision="approved", reason="reviewed", idempotency_key="recheck-approval")
            attempt = db.prepare_publication_attempt(scope, proposal_id=proposal["id"], revision=1, payload=payload, idempotency_key="recheck-attempt", actor_id="operator")
            db.revoke_approval(scope, proposal["id"], revision=1, actor_id="reviewer", reason="policy changed")
            platform = WorkerPlatform(db)
            with pytest.raises(Exception, match="Proposta"):
                platform.send_publication_attempt(scope, attempt["id"], expected_version=1, idempotency_key="recheck-send", execute_external=True, authorized_reference="approval-ref")
            assert calls == []
    finally:
        with db:
            with db._scoped(scope) as cur:
                for table in ("publication_attempts", "approval_decisions", "proposals", "cases", "audit_events", "idempotency_keys"):
                    cur.execute(f"DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
