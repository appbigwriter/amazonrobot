"""HTTP contract for persisted offer/capacity observations (SPEC-18)."""

from __future__ import annotations

import os
from pathlib import Path
from decimal import Decimal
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
    values = dotenv_values(Path(__file__).parents[1] / ".env")
    return values.get("DATABASE_URL")


@pytest.mark.integration
def test_offer_readiness_returns_observed_stock_capacity_and_fail_closed_unknown_snapshot():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "offer-api-" + str(uuid4()), "account_id": "offer-account", "marketplace_id": "offer-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_READER_TOKEN": "offer-reader-token",
                       "AUTHORITY_READER_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_READER_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_READER_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    complete_id = None
    unknown_id = None
    try:
        with db:
            db.migrate()
            complete = db.create_product(scope, name="Observed offer", sku="OFFER-1", currency="USD",
                observed={"observed_at": "2026-12-09T12:00:00Z", "availability": "available",
                          "stock": {"status": "observed", "units": 10},
                          "capacity": {"units_per_period": 8, "period": "day", "source_ref": "cap-1"},
                          "delivery_context": {"region": "BR-SP", "shipping_cost": "12.00", "promise": "3d"}},
                idempotency_key="offer-complete")
            complete_id = complete["id"]
            unknown = db.create_product(scope, name="Unobserved offer", sku="OFFER-2", currency="USD",
                                        idempotency_key="offer-unknown")
            unknown_id = unknown["id"]
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer offer-reader-token"}
            ready = client.get(f"/api/products/{complete_id}/offer-readiness",
                               params={**scope, "region": "BR-SP"}, headers=headers)
            assert ready.status_code == 200, ready.text
            payload = ready.json()
            assert payload["status"] == "ready"
            assert Decimal(payload["stock"]["units"]) == Decimal("10")
            assert Decimal(payload["capacity"]["units_per_period"]) == Decimal("8")
            assert payload["delivery_context"]["promise"] == "3d"
            assert payload["external_mutation"] == "not_executed"
            pending = client.get(f"/api/products/{unknown_id}/offer-readiness",
                                 params={**scope, "region": "BR-SP"}, headers=headers)
            assert pending.status_code == 200, pending.text
            assert pending.json()["status"] == "pending"
            assert "offer_snapshot" in pending.json()["missing_data"]
            assert pending.json()["delivery_context"]["promise"] is None
            denied = client.get(f"/api/products/{complete_id}/offer-readiness",
                                params={**scope, "account_id": "foreign-account", "region": "BR-SP"}, headers=headers)
            assert denied.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.products WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
