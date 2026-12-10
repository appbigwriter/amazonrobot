"""HTTP contract for bounded Ads monitoring and stop criteria."""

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
from team_amazon.ads_stop_rules import evaluate_stop_rules


def _dsn() -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    return dotenv_values(Path(__file__).parents[1] / ".env").get("DATABASE_URL")


def test_stop_rules_are_unknown_when_metric_is_missing():
    result = evaluate_stop_rules(["acos_gt_40", "stock_below_3"], metrics={"acos": 20})
    assert result["status"] == "unknown"
    assert "metric:stock" in result["missing_data"]


@pytest.mark.integration
def test_limited_test_evaluation_keeps_underpowered_sample_inconclusive():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "ads-eval-api-" + str(uuid4()), "account_id": "ads-eval-account", "marketplace_id": "ads-eval-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_OPERATOR_TOKEN": "ads-eval-token",
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            limited = db.create_evidence(scope, source_type="operator:limited-test", source_ref="operator:limited-test",
                checksum="ads-eval-test-checksum", classification="proposal",
                observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc),
                metadata={"test_id": "ads-test-eval", "status": "eligible_for_review", "stop_rules": ["acos_gt_40"]})
            result_evidence = db.create_evidence(scope, source_type="manual:ads-result", source_ref="ads-result",
                checksum="ads-eval-result-checksum", classification="observation",
                observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc), metadata={"sample": 1})
            cost_evidence = db.create_evidence(scope, source_type="manual:ads-cost", source_ref="ads-cost",
                checksum="ads-eval-cost-checksum", classification="observation",
                observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc), metadata={"currency": "USD"})
            baseline_evidence = db.create_evidence(scope, source_type="manual:ads-baseline", source_ref="ads-baseline",
                checksum="ads-eval-baseline-checksum", classification="observation",
                observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc), metadata={"window": "prior"})
        with TestClient(create_app(WorkerPlatform(db))) as client:
            response = client.post("/api/ads/limited-tests/ads-test-eval/evaluate", headers={"Authorization": "Bearer ads-eval-token"}, json={
                "context": scope, "test_id": "ads-test-eval", "version": "v1", "design": "controlled",
                "minimum_samples": 100, "sample_count": 5, "evidence_refs": [result_evidence["id"]],
                "baseline_evidence_ref": baseline_evidence["id"],
                "cost_evidence_refs": [cost_evidence["id"]],
                "observed_effect": "positive", "decision_rules": [{"if": "positive", "then": "maintain"}],
                "idempotency_key": "ads-evaluation-once"})
            assert response.status_code == 200, response.text
            body = response.json()
            assert body["result"] == "inconclusive"
            assert "sample_size" in body["missing_data"]
            assert body["causal_claim"] is False and body["external_mutation"] is False
            assert body["cost_evidence_refs"] == [cost_evidence["id"]]
            assert body["costs_linked"] is True
            assert body["baseline_evidence_ref"] == baseline_evidence["id"]
            assert body["baseline_linked"] is True
            repeated = client.post("/api/ads/limited-tests/ads-test-eval/evaluate", headers={"Authorization": "Bearer ads-eval-token"}, json={
                "context": scope, "test_id": "ads-test-eval", "version": "v1", "design": "controlled",
                "minimum_samples": 100, "sample_count": 5, "evidence_refs": [result_evidence["id"]],
                "baseline_evidence_ref": baseline_evidence["id"],
                "cost_evidence_refs": [cost_evidence["id"]],
                "observed_effect": "positive", "decision_rules": [{"if": "positive", "then": "maintain"}],
                "idempotency_key": "ads-evaluation-once"})
            assert repeated.status_code == 200, repeated.text
            assert repeated.json()["evidence_id"] == body["evidence_id"]
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_ads_monitoring_api_blocks_spend_when_stop_rule_or_budget_is_triggered():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "ads-monitor-api-" + str(uuid4()), "account_id": "ads-monitor-account", "marketplace_id": "ads-monitor-market"}
    os.environ.update({"DATABASE_URL": dsn, "AMAZON_CURRENCY": "USD", "AMAZON_TIMEZONE": "UTC",
                       "AUTHORITY_OPERATOR_TOKEN": "ads-monitor-token",
                       "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
                       "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
                       "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            evidence = db.create_evidence(scope, source_type="operator:limited-test", source_ref="operator:limited-test",
                checksum="ads-monitor-test-checksum", classification="proposal",
                observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc),
                metadata={"test_id": "ads-test-monitor", "status": "eligible_for_review", "stop_rules": ["acos_gt_40", "stock_below_3"]})
            db.save_budget_envelope(scope, envelope_ref="ads-daily", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", limit_amount="80", observed_spend="20",
                pending_estimate="0", safety_margin="0", policy_revision="p1", actor_id="finance-1",
                observed_spend_status="known", observed_spend_at=datetime.now(timezone.utc),
                native_limit_verified=False)
            db.save_budget_envelope(scope, envelope_ref="ads-verified", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", limit_amount="80", observed_spend="20",
                pending_estimate="0", safety_margin="0", policy_revision="p1", actor_id="finance-1",
                observed_spend_status="known", observed_spend_at=datetime.now(timezone.utc),
                native_limit_verified=True)
            reservation = db.reserve_budget(scope, envelope_ref="ads-verified", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", amount="5", reservation_ref="campaign-a",
                idempotency_key="ads-reservation-once", limit_amount="80", policy_revision="p1",
                actor_id="finance-1")
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer ads-monitor-token"}
            observed_at = datetime.now(timezone.utc).isoformat()
            body = {"context": scope, "test_id": "ads-test-monitor", "currency": "USD",
                    "observed_spend": "10", "observed_at": observed_at, "limit": "100", "reserved": "5",
                    "tolerance_seconds": 86400, "policy_revision": "p1", "current_policy_revision": "p1",
                    "idempotency_key": "ads-monitor-current-once",
                    "increase": "10", "metrics": {"acos": "20", "stock": "10"}}
            current = client.post("/api/ads/limited-tests/ads-test-monitor/monitor", json=body, headers=headers)
            assert current.status_code == 200, current.text
            assert current.json()["monitor"]["status"] == "current"
            assert current.json()["stop_evaluation"]["status"] == "clear"
            assert current.json()["adjustment"]["reason"] == "authorization_required"
            repeated = client.post("/api/ads/limited-tests/ads-test-monitor/monitor", json=body, headers=headers)
            assert repeated.status_code == 200, repeated.text
            assert repeated.json()["evidence_id"] == current.json()["evidence_id"]
            triggered = client.post("/api/ads/limited-tests/ads-test-monitor/monitor", json={**body,
                "idempotency_key": None, "observed_spend": "95", "metrics": {"acos": "50", "stock": "10"}}, headers=headers)
            assert triggered.status_code == 200, triggered.text
            result = triggered.json()
            assert result["monitor"]["status"] == "paused"
            assert result["stop_evaluation"]["status"] == "triggered"
            assert result["adjustment"]["status"] == "blocked"
            assert result["external_mutation"] is False
            persisted = client.post("/api/ads/limited-tests/ads-test-monitor/monitor", json={**body,
                "idempotency_key": None, "limit": "999", "reserved": "0",
                "observed_spend": "1", "observed_at": observed_at, "increase": "10",
                "budget_envelope_ref": "ads-daily", "budget_period_start": "2026-12-09",
                "budget_period_end": "2026-12-09", "metrics": {"acos": "20", "stock": "10"}}, headers=headers)
            assert persisted.status_code == 200, persisted.text
            persisted_body = persisted.json()
            assert persisted_body["budget_source"] == "persisted_envelope"
            assert persisted_body["budget_envelope"]["native_limit_verified"] is False
            assert persisted_body["monitor"]["limit"] == "80.000000"
            assert persisted_body["monitor"]["observed_spend"] == "20.000000"
            assert persisted_body["adjustment"]["reason"] == "native_limit_unverified"
            verified = client.post("/api/ads/limited-tests/ads-test-monitor/monitor", json={**body,
                "idempotency_key": None, "authorization_ref": "auth-1", "budget_envelope_ref": "ads-verified",
                "budget_reservation_ref": "campaign-a", "budget_period_start": "2026-12-09",
                "budget_period_end": "2026-12-09", "increase": "10", "metrics": {"acos": "20", "stock": "10"}}, headers=headers)
            assert verified.status_code == 200, verified.text
            assert verified.json()["budget_envelope"]["reservation_status"] == "reserved"
            assert verified.json()["adjustment"]["status"] == "eligible_for_review"
            with db:
                db.reconcile_budget_reservation(scope, reservation["id"], outcome="released", expected_version=1)
            released = client.post("/api/ads/limited-tests/ads-test-monitor/monitor", json={**body,
                "idempotency_key": None, "authorization_ref": "auth-1", "budget_envelope_ref": "ads-verified",
                "budget_reservation_ref": "campaign-a", "budget_period_start": "2026-12-09",
                "budget_period_end": "2026-12-09", "increase": "10", "metrics": {"acos": "20", "stock": "10"}}, headers=headers)
            assert released.status_code == 200, released.text
            assert released.json()["adjustment"]["reason"] == "reservation_unavailable"
            denied = client.post("/api/ads/limited-tests/ads-test-monitor/monitor", json={**body,
                "context": {**scope, "account_id": "foreign-account"}}, headers=headers)
            assert denied.status_code == 403
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
