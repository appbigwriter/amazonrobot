"""HTTP contract for versioned, contextual per-item cost models."""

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
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    return dotenv_values(Path(__file__).parents[1] / ".env").get("DATABASE_URL")


@pytest.mark.integration
def test_economics_api_versions_cost_model_and_reports_missing_logistics():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "economics-api-" + str(uuid4()), "account_id": "economics-account", "marketplace_id": "economics-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_OPERATOR_TOKEN": "economics-api-token",
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    product_id = None
    try:
        with db:
            db.migrate()
            product_id = db.create_product(scope, name="Economics product", sku="ECON-1", currency="USD",
                                           idempotency_key="economics-product")["id"]
        inputs = {"price": "100.00", "unit_cost": "30.00", "fees": "10.00", "shipping": "0",
                  "taxes": "2.00", "packaging": "3.00", "currency": "USD", "observed_on": "2026-12-09",
                  "missing_costs": ["shipping"]}
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer economics-api-token"}
            saved = client.post(f"/api/products/{product_id}/economics",
                                json={"context": scope, "inputs": inputs}, headers=headers)
            assert saved.status_code == 200, saved.text
            body = saved.json()
            assert body["economic_version"] == 1
            assert body["result"]["status"] == "estimated"
            assert body["result"]["missing_costs"] == ["shipping"]
            latest = client.get(f"/api/products/{product_id}/economics",
                                params=scope, headers=headers)
            assert latest.status_code == 200, latest.text
            assert latest.json()["economic_version"] == 1
            assert latest.json()["inputs"]["currency"] == "USD"
            denied = client.post(f"/api/products/{product_id}/economics",
                                 json={"context": {**scope, "account_id": "foreign-account"}, "inputs": inputs},
                                 headers=headers)
            assert denied.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.products WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_pricing_scenarios_api_compares_logistics_without_external_mutation():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "pricing-api-" + str(uuid4()), "account_id": "pricing-account", "marketplace_id": "pricing-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_OPERATOR_TOKEN": "pricing-api-token",
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            product_id = db.create_product(scope, name="Pricing product", sku="PRICE-1", currency="USD",
                                           idempotency_key="pricing-product")["id"]
        inputs = {"price": "100.00", "unit_cost": "30.00", "fees": "10.00", "shipping": "5.00",
                  "taxes": "2.00", "packaging": "3.00", "currency": "USD", "observed_on": "2026-12-09"}
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer pricing-api-token"}
            saved = client.post(f"/api/products/{product_id}/economics",
                                json={"context": scope, "inputs": inputs}, headers=headers)
            assert saved.status_code == 200, saved.text
            evidence_id = saved.json()["evidence_id"]
            compared = client.post(f"/api/products/{product_id}/pricing-scenarios", headers=headers, json={
                "context": scope, "evidence_refs": [evidence_id],
                "scenarios": [{"id": "base", "price": "100", "ads_spend": "10"},
                              {"id": "discount", "discount_pct": "10", "ads_spend": "8"}],
                "logistics_options": [
                    {"id": "custom-incompatible", "mode": "merchant", "shipping_cost": "8", "promise_days": 3, "source_ref": "log-1", "compatible_with_custom": False},
                    {"id": "standard", "mode": "carrier", "shipping_cost": "12", "promise_days": 5, "source_ref": "log-2", "compatible_with_custom": True}],
                "personalization_required": True})
            assert compared.status_code == 200, compared.text
            body = compared.json()
            assert body["pricing"]["status"] == "ready_for_review"
            assert body["logistics"]["recommended_option_id"] == "standard"
            assert body["logistics"]["options"][0]["status"] == "excluded"
            assert body["external_mutation"] is False
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.products WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_commercial_change_requires_current_cost_model_and_returns_before_after():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "commercial-api-" + str(uuid4()), "account_id": "commercial-account", "marketplace_id": "commercial-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_OPERATOR_TOKEN": "commercial-api-token",
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            product_id = db.create_product(scope, name="Commercial product", sku="COMM-1", currency="USD",
                                           idempotency_key="commercial-product")["id"]
        inputs = {"price": "100.00", "unit_cost": "30.00", "fees": "10.00", "shipping": "5.00",
                  "taxes": "2.00", "packaging": "3.00", "currency": "USD", "observed_on": "2026-12-09",
                  "valid_until": "2027-01-31"}
        stale_inputs = {**inputs, "valid_until": "2026-01-01"}
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer commercial-api-token"}
            saved = client.post(f"/api/products/{product_id}/economics",
                                json={"context": scope, "inputs": inputs}, headers=headers)
            assert saved.status_code == 200, saved.text
            prepared = client.post(f"/api/products/{product_id}/commercial-change", headers=headers, json={
                "context": scope, "proposed_price": "120", "effective_from": "2027-01-01",
                "effective_until": "2027-01-31", "verification_plan": ["confirm price", "reconcile listing"],
                "expected_economic_version": 1})
            assert prepared.status_code == 200, prepared.text
            body = prepared.json()
            assert body["status"] == "ready_for_review"
            assert body["before"]["price"] == "100.00"
            assert body["after"]["price"] == "120"
            assert body["approval_required"] is True and body["external_mutation"] is False
            stale = client.post(f"/api/products/{product_id}/economics",
                                json={"context": scope, "inputs": stale_inputs}, headers=headers)
            assert stale.status_code == 200, stale.text
            blocked = client.post(f"/api/products/{product_id}/commercial-change", headers=headers, json={
                "context": scope, "proposed_price": "130", "effective_from": "2027-02-01",
                "effective_until": "2027-02-28", "verification_plan": ["revalidate costs"],
                "expected_economic_version": 2})
            assert blocked.status_code == 200, blocked.text
            assert blocked.json()["status"] == "blocked"
            assert blocked.json()["revalidation_required"] is True
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.products WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
