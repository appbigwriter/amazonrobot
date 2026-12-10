from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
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
def test_ads_limited_history_roundtrip_is_scoped_and_paginated():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "ads-limited-history-" + str(uuid4()),
             "account_id": "ads-limited-history-account", "marketplace_id": "A2Q3Y263D00KWC"}
    token = "ads-limited-history-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
                       "AMAZON_SP_API_SELLER_ID": scope["account_id"],
                       "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
                       "AUTHORITY_READER_TOKEN": token,
                       "AUTHORITY_READER_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_READER_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_READER_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    now = datetime.now(timezone.utc)
    phases = (
        ("operator:limited-test", {"status": "eligible_for_review"}),
        ("operator:ads-monitoring", {"adjustment": {"status": "blocked"}, "metrics": {"acos": 99}}),
        ("operator:ads-evaluation", {"status": "inconclusive", "version": "v1"}),
    )
    try:
        with db:
            assert set(db.migrate()).issubset({"001_custom_amazonrobot.sql", "002_onboarding_sessions.sql", "003_runtime_governance.sql", "004_conceptual_domain.sql"})
            for index, (source_type, details) in enumerate(phases):
                db.create_evidence(
                    scope, source_type=source_type, source_ref=f"phase-{index}",
                    checksum=f"ads-history-{uuid4()}", classification="fixture",
                    observed_at=now + timedelta(seconds=index),
                    collected_at=now + timedelta(seconds=index),
                    metadata={"test_id": "test-db-1", **details})
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": f"Bearer {token}"}
            first = client.get("/api/ads/limited-tests/test-db-1/history",
                               params={**scope, "limit": 2}, headers=headers)
            assert first.status_code == 200, first.text
            assert len(first.json()["items"]) == 2
            assert first.json()["next_cursor"] == 2
            assert "metrics" not in first.json()["items"][1]
            second = client.get("/api/ads/limited-tests/test-db-1/history",
                                params={**scope, "limit": 2, "cursor": 2}, headers=headers)
            assert second.status_code == 200, second.text
            assert len(second.json()["items"]) == 1
            assert second.json()["next_cursor"] is None
            foreign = client.get("/api/ads/limited-tests/test-db-1/history",
                                 params={**scope, "account_id": "foreign-account"}, headers=headers)
            assert foreign.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                for table in ("audit_events", "evidences"):
                    cur.execute(f"DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s",
                                (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
