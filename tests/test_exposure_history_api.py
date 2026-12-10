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
def test_ads_exposure_history_roundtrip_is_scoped_and_redacted():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "exposure-history-" + str(uuid4()),
             "account_id": "exposure-history-account", "marketplace_id": "A2Q3Y263D00KWC"}
    token = "exposure-history-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
                       "AMAZON_SP_API_SELLER_ID": scope["account_id"],
                       "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
                       "AUTHORITY_READER_TOKEN": token,
                       "AUTHORITY_READER_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_READER_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_READER_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    body = {"context": scope, "period": {"from": "2026-12-01", "to": "2026-12-31"},
            "limit": "100.00", "observed_spend": "20.00",
            "pending_estimates": [{"ref": "estimate-1", "amount": "10.25", "kind": "forecast"}],
            "reservations": [{"ref": "reserve-1", "amount": "5.00"}], "safety_margin": "10.00",
            "calculated_at": "2026-12-09T12:00:00Z", "policy_revision": "policy-v1",
            "current_policy_revision": "policy-v1", "native_limit_verified": True,
            "spend_age_seconds": 301, "tolerance_seconds": 300}
    try:
        with db:
            assert set(db.migrate()).issubset({"001_custom_amazonrobot.sql", "002_onboarding_sessions.sql", "003_runtime_governance.sql", "004_conceptual_domain.sql"})
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": f"Bearer {token}"}
            preview = client.post("/api/ads/exposure/preview", json=body, headers=headers)
            assert preview.status_code == 200, preview.text
            history = client.get("/api/ads/exposure/history", params={**scope, "limit": 10}, headers=headers)
            assert history.status_code == 200, history.text
            item = history.json()["items"][0]
            assert item["policy_revision"] == "policy-v1"
            assert item["increase_blocked"] is True
            assert item["snapshot_status"] == "estimated"
            assert item["native_limit_verified"] is True
            assert item["containment"] == "review_policy"
            assert item["spend_age_seconds"] == 301
            assert "observed_spend" not in item
            foreign = client.get("/api/ads/exposure/history",
                                 params={**scope, "account_id": "foreign-account"}, headers=headers)
            assert foreign.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s",
                            (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
