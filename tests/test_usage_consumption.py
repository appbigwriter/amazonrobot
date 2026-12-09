"""Focused contract tests for contextual AI/tool consumption (SPEC-19)."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    values = dotenv_values(Path(__file__).parents[1] / ".env")
    return values.get("DATABASE_URL")


@pytest.mark.integration
def test_usage_is_scoped_idempotent_and_unknown_cost_is_not_free():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "usage-test-" + str(uuid4()), "account_id": "usage-account", "marketplace_id": "usage-market"}
    foreign = {**scope, "account_id": "foreign-account"}
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            unknown = db.record_usage(scope, task_id="task-1", agent_id="agent-1", units="12.5",
                                      currency="USD", cost_status="unknown", period="2026-12",
                                      metadata={"model": "fixture"}, idempotency_key="usage-once")
            assert unknown["cost"] is None and unknown["cost_available"] is False
            assert unknown["cost_domain"] == "ai" and unknown["external_mutation"] is False
            repeated = db.record_usage(scope, task_id="task-1", agent_id="agent-1", units="12.5",
                                       currency="USD", cost_status="unknown", period="2026-12",
                                       metadata={"model": "fixture"}, idempotency_key="usage-once")
            assert repeated["id"] == unknown["id"]
            with pytest.raises(DomainError, match="outro payload"):
                db.record_usage(scope, task_id="task-1", agent_id="agent-1", units="13",
                                currency="USD", cost_status="unknown", period="2026-12",
                                metadata={"model": "fixture"}, idempotency_key="usage-once")
            with pytest.raises(DomainError, match="outro contexto"):
                db.record_usage(foreign, task_id="foreign-task", agent_id="agent-1", units="1",
                                currency="USD", cost_status="unknown", period="2026-12",
                                idempotency_key="usage-once")
            known = db.record_usage(scope, task_id="task-2", agent_id="agent-1", units="2",
                                    currency="USD", cost="0.25", cost_status="known", period="2026-12",
                                    idempotency_key="usage-known")
            assert known["cost_available"] is True
            snapshot = db.list_usage(scope, period="2026-12")
            assert len(snapshot["items"]) == 2
            assert snapshot["summary"]["units"] == "14.500000"
            assert snapshot["summary"]["total_cost"] == "0.250000"
            assert snapshot["summary"]["cost_status"] == "unknown"
            assert snapshot["summary"]["cost_available"] is False
            assert snapshot["summary"]["missing_cost_count"] == 1
            assert db.list_usage(foreign, period="2026-12")["items"] == []
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.usage_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_usage_api_exposes_permissions_and_keeps_cost_unknown():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "usage-api-" + str(uuid4()), "account_id": "usage-api-account", "marketplace_id": "usage-api-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_OPERATOR_TOKEN": "usage-api-token",
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer usage-api-token"}
            body = {"context": scope, "task_id": "task-api", "agent_id": "agent-api", "units": "3",
                    "currency": "USD", "cost_status": "unknown", "period": "2026-12",
                    "idempotency_key": "usage-api-once"}
            created = client.post("/api/usage", json=body, headers=headers)
            assert created.status_code == 201, created.text
            assert created.json()["cost"] is None and created.json()["cost_available"] is False
            listed = client.get("/api/usage", params={**scope, "period": "2026-12"}, headers=headers)
            assert listed.status_code == 200, listed.text
            assert listed.json()["summary"]["cost_available"] is False
            assert listed.json()["summary"]["ads_excluded"] is True
            assert listed.json()["permissions"]["scope"]["account_id"] == scope["account_id"]
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.usage_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
