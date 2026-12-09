"""HTTP contract for bounded Ads test preparation (SPEC-16)."""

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
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    return dotenv_values(Path(__file__).parents[1] / ".env").get("DATABASE_URL")


@pytest.mark.integration
def test_limited_test_api_uses_server_facts_and_blocks_unknown_inventory():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "limited-api-" + str(uuid4()), "account_id": "limited-account", "marketplace_id": "limited-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_OPERATOR_TOKEN": "limited-api-token",
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            observed = {"observed_at": "2026-12-09T12:00:00Z", "availability": "available",
                        "stock": {"status": "observed", "units": 15},
                        "capacity": {"units_per_period": 10, "period": "day", "source_ref": "capacity-1"},
                        "delivery_context": {"region": "BR-SP", "shipping_cost": "10", "promise": "3d"},
                        "inventory": {"status": "observed", "units": 15}}
            product = db.create_product(scope, name="Limited test product", sku="LIMIT-1", currency="USD",
                                        observed=observed, idempotency_key="limited-product")
            evidence = db.create_evidence(scope, source_type="manual:readiness", source_ref="readiness-1",
                checksum="limited-readiness-checksum", classification="observation",
                observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc),
                metadata={"product_id": product["id"], "status": "ready"})
            unknown = db.create_product(scope, name="Unknown inventory", sku="LIMIT-2", currency="USD",
                                        idempotency_key="limited-unknown")
        economics = {"price": "100", "unit_cost": "30", "fees": "10", "shipping": "5", "taxes": "2", "packaging": "3",
                     "currency": "USD", "observed_on": "2026-12-09", "valid_until": "2027-01-31"}
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer limited-api-token"}
            saved = client.post(f"/api/products/{product['id']}/economics",
                                json={"context": scope, "inputs": economics}, headers=headers)
            assert saved.status_code == 200, saved.text
            body = {"context": scope, "product_id": product["id"], "test_id": "ads-test-1",
                    "region": "BR-SP", "objective": "validate demand", "targeting": [{"type": "keyword", "value": "demo"}],
                    "budget": {"amount": "50", "currency": "USD", "period": "daily", "policy_ref": "policy-1"},
                    "duration": "7d", "stop_rules": ["acos_gt_40"], "product_evidence_refs": [evidence["id"]]}
            body["idempotency_key"] = "ads-prepare-once"
            prepared = client.post("/api/ads/limited-tests", json=body, headers=headers)
            assert prepared.status_code == 201, prepared.text
            result = prepared.json()
            assert result["status"] == "eligible_for_review"
            assert result["execution_status"] == "not_started"
            assert result["external_mutation"] == "not_executed"
            repeated = client.post("/api/ads/limited-tests", json=body, headers=headers)
            assert repeated.status_code == 201, repeated.text
            assert repeated.json()["evidence_id"] == result["evidence_id"]
            blocked = client.post("/api/ads/limited-tests", json={**body, "product_id": unknown["id"], "test_id": "ads-test-unknown"}, headers=headers)
            assert blocked.status_code == 201, blocked.text
            assert blocked.json()["status"] == "pending"
            assert "inventory_confirmation" in blocked.json()["missing_data"]
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.products WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
