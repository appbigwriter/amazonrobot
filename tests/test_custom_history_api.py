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
def test_custom_readiness_history_roundtrip_is_scoped_and_bounded():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "custom-history-" + str(uuid4()),
             "account_id": "custom-history-account", "marketplace_id": "A2Q3Y263D00KWC"}
    token = "custom-history-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
                       "AMAZON_SP_API_SELLER_ID": scope["account_id"],
                       "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
                       "AUTHORITY_OPERATOR_TOKEN": token,
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    now = datetime.now(timezone.utc)
    try:
        with db:
            assert set(db.migrate()).issubset({"001_custom_amazonrobot.sql", "002_onboarding_sessions.sql", "003_runtime_governance.sql", "004_conceptual_domain.sql"})
            product = db.create_product(scope, name="Custom history product", sku="CUSTOM-HISTORY-" + str(uuid4()))
            evidence = db.create_evidence(
                scope, source_type="manual:eligibility", source_ref="eligibility-check",
                checksum="custom-history-checksum-" + str(uuid4()), classification="manual",
                observed_at=now, collected_at=now, metadata={"origin": "fixture"})
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": f"Bearer {token}"}
            readiness = client.post(f"/api/products/{product['id']}/custom/readiness", headers=headers, json={
                "context": scope, "personalization_need": True, "regional_availability": "available",
                "product_suitability": "suitable",
                "eligibility": {"status": "confirmed", "checked_at": "2026-12-09T10:00:00Z",
                                 "valid_until": "2027-01-01", "evidence_refs": [evidence["id"]],
                                 "rule_refs": ["rule-custom-1"]},
            })
            assert readiness.status_code == 200, readiness.text
            history = client.get(f"/api/products/{product['id']}/custom/readiness/history",
                                 params={**scope, "limit": 1}, headers=headers)
            assert history.status_code == 200, history.text
            item = history.json()["items"][0]
            assert item["evidence_refs"] == [evidence["id"]]
            assert item["eligibility_status"] == "confirmed"
            assert "eligibility" not in item
            foreign = client.get(f"/api/products/{product['id']}/custom/readiness/history",
                                 params={**scope, "account_id": "foreign-account"}, headers=headers)
            assert foreign.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                for table in ("audit_events", "evidences", "products"):
                    cur.execute(f"DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s",
                                (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
