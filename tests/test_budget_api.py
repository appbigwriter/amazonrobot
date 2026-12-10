"""HTTP contract for the context-bound budget reservation ledger."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.persistence import PostgresPersistence


@pytest.mark.integration
def test_budget_routes_preserve_scope_idempotency_and_unknown_reservation():
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    dsn = cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "budget-api-" + str(uuid4()), "account_id": "budget-api-account", "marketplace_id": "budget-api-market"}
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"], "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"], "AUTHORITY_OPERATOR_TOKEN": "budget-api-token", "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"], "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    payload = {"context": scope, "period_start": "2026-12-09", "period_end": "2026-12-09", "currency": "USD", "amount": "20.10", "reservation_ref": "campaign-api", "idempotency_key": "budget-api-once", "limit_amount": "100", "policy_revision": "policy-api"}
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer budget-api-token"}
            first = client.post("/api/budgets/ads-daily/reservations", json=payload, headers=headers)
            assert first.status_code == 201, first.text
            reservation = first.json()
            repeated = client.post("/api/budgets/ads-daily/reservations", json={**payload, "amount": "99", "reservation_ref": "changed"}, headers=headers)
            assert repeated.status_code == 201 and repeated.json()["id"] == reservation["id"]
            economic = client.post("/api/budgets/ads-daily/economic-model", json={"context": scope,
                "period_start": "2026-12-09", "period_end": "2026-12-09", "currency": "USD",
                "expected_version": 1, "model_ref": "economics-api-v1", "status": "published",
                "valid_until": "2026-12-31", "costs_considered": ["fees"], "gaps": [],
                "source_refs": ["evidence-api"]}, headers=headers)
            assert economic.status_code == 200, economic.text
            assert economic.json()["investment_ready"] is True
            observation = client.put("/api/budgets/ads-daily/observation", json={"context": scope,
                "period_start": "2026-12-09", "period_end": "2026-12-09", "currency": "USD",
                "expected_version": 2, "observed_spend": "10", "pending_estimate": "5",
                "observed_spend_status": "known",
                "observed_spend_at": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
                "spend_tolerance_seconds": 3600, "native_limit_verified": False}, headers=headers)
            assert observation.status_code == 200, observation.text
            assert observation.json()["monitoring_status"] == "stale"
            envelope = client.get("/api/budgets/ads-daily", params={**scope, "period_start": "2026-12-09", "period_end": "2026-12-09", "currency": "USD"}, headers=headers)
            assert envelope.status_code == 200 and envelope.json()["reserved"] == "20.100000"
            assert envelope.json()["economic_status"] == "published" and envelope.json()["investment_ready"] is True
            assert envelope.json()["monitoring_status"] == "stale" and envelope.json()["increase_blocked"] is True
            reconciled = client.post(f"/api/budgets/reservations/{reservation['id']}/reconcile", json={"context": scope, "expected_version": 1, "outcome": "unknown"}, headers=headers)
            assert reconciled.status_code == 200 and reconciled.json()["status"] == "unknown" and reconciled.json()["external_mutation"] is False
            denied = client.get("/api/budgets/ads-daily", params={**scope, "account_id": "foreign-account", "period_start": "2026-12-09", "period_end": "2026-12-09", "currency": "USD"}, headers=headers)
            assert denied.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_budget_reservations_are_atomic_under_concurrency():
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    dsn = cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "budget-race-" + str(uuid4()), "account_id": "budget-race-account", "marketplace_id": "budget-race-market"}
    setup = PostgresPersistence(dsn)
    try:
        with setup:
            setup.migrate()
            setup.save_budget_envelope(scope, envelope_ref="race", period_start="2026-12-10", period_end="2026-12-10",
                                       currency="USD", limit_amount="50", observed_spend="0", pending_estimate="0",
                                       safety_margin="0", policy_revision="race-v1", actor_id="finance")

        def reserve(ref: str):
            worker = PostgresPersistence(dsn)
            try:
                with worker:
                    return worker.reserve_budget(scope, envelope_ref="race", period_start="2026-12-10", period_end="2026-12-10",
                                                 currency="USD", amount="40", reservation_ref=ref,
                                                 idempotency_key=ref, limit_amount="50", policy_revision="race-v1", actor_id="finance")
            except Exception as exc:  # expected loser is a domain budget conflict
                return {"error": getattr(exc, "code", type(exc).__name__)}
            finally:
                worker.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(reserve, ("race-a", "race-b")))
        assert sum("error" not in result for result in results) == 1
        assert sum(result.get("error") == "budget_exceeded" for result in results) == 1
        with setup:
            reservations = setup.list_budget_reservations(scope, envelope_ref="race", period_start="2026-12-10", period_end="2026-12-10", currency="USD")
            assert len(reservations) == 1 and reservations[0]["amount"] == "40.000000"
    finally:
        with setup:
            with setup._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        setup.close()
