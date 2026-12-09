"""PostgreSQL budget reservation ledger tests (SPEC-07 / SPEC-46)."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from team_amazon.contracts import ConflictError, DomainError
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    env_file = Path(__file__).parents[1] / ".env"
    if not env_file.exists():
        return None
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


@pytest.mark.integration
def test_budget_reservation_is_atomic_idempotent_and_unknown_is_retained():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "budget-test-" + str(uuid4()), "account_id": "budget-account", "marketplace_id": "budget-market"}
    foreign = {**scope, "account_id": "foreign-account"}
    db = PostgresPersistence(dsn)
    envelope = {"envelope_ref": "ads-daily", "period_start": "2026-12-09", "period_end": "2026-12-09", "currency": "USD", "limit_amount": "100", "policy_revision": "policy-1", "actor_id": "finance-1", "observed_spend": "10", "pending_estimate": "5", "safety_margin": "5"}
    try:
        with db:
            db.migrate()
            saved = db.save_budget_envelope(scope, **envelope)
            assert saved["version"] == 1
            economic = db.link_budget_economic_model(scope, envelope_ref="ads-daily", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", expected_version=1, model_ref="economics-v1",
                status="published", valid_until="2026-12-31", costs_considered=["fees", "shipping"],
                gaps=[], source_refs=["evidence-economics"], actor_id="finance-1")
            assert economic["investment_ready"] is True and economic["version"] == 2
            estimated = db.link_budget_economic_model(scope, envelope_ref="ads-daily", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", expected_version=2, model_ref="economics-v2",
                status="estimated", valid_until=None, costs_considered=["fees"], gaps=["returns"],
                source_refs=["evidence-partial"], actor_id="finance-1")
            assert estimated["investment_ready"] is False
            stale = db.update_budget_observation(scope, envelope_ref="ads-daily", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", observed_spend="10", pending_estimate="5",
                observed_spend_status="known", observed_spend_at=datetime.now(timezone.utc) - timedelta(hours=2),
                spend_tolerance_seconds=3600, native_limit_verified=False, expected_version=3, actor_id="finance-1")
            assert stale["monitoring_status"] == "stale" and stale["increase_blocked"] is True
            current = db.update_budget_observation(scope, envelope_ref="ads-daily", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", observed_spend="10", pending_estimate="5",
                observed_spend_status="known", observed_spend_at=datetime.now(timezone.utc),
                spend_tolerance_seconds=3600, native_limit_verified=True, expected_version=4, actor_id="finance-1")
            assert current["monitoring_status"] == "current" and current["increase_blocked"] is False
            unverified = db.update_budget_observation(scope, envelope_ref="ads-daily", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", observed_spend="10", pending_estimate="5",
                observed_spend_status="known", observed_spend_at=datetime.now(timezone.utc),
                spend_tolerance_seconds=3600, native_limit_verified=False, expected_version=5, actor_id="finance-1")
            assert unverified["monitoring_status"] == "current"
            assert unverified["increase_blocked"] is True
            assert unverified["containment"] == "review_policy"
            first = db.reserve_budget(scope, **envelope, amount="60", reservation_ref="campaign-a", idempotency_key="budget-once")
            repeated = db.reserve_budget(scope, **envelope, amount="99", reservation_ref="changed", idempotency_key="budget-once")
            assert repeated["id"] == first["id"]
            with pytest.raises(DomainError, match="excede"):
                db.reserve_budget(scope, **envelope, amount="25", reservation_ref="campaign-b", idempotency_key="budget-two")
            unknown = db.reconcile_budget_reservation(scope, first["id"], outcome="unknown", expected_version=1)
            assert unknown["status"] == "unknown"
            assert db.get_budget_envelope(scope, envelope_ref="ads-daily", period_start="2026-12-09", period_end="2026-12-09", currency="USD")["reserved"] == "60.000000"
            with pytest.raises(ConflictError):
                db.reconcile_budget_reservation(scope, first["id"], outcome="released", expected_version=1)
            released = db.reconcile_budget_reservation(scope, first["id"], outcome="failed", expected_version=2)
            assert released["status"] == "released"
            second = db.reserve_budget(scope, **envelope, amount="80", reservation_ref="campaign-b", idempotency_key="budget-three")
            assert second["status"] == "reserved"
            assert db.list_budget_reservations(foreign, envelope_ref="ads-daily", period_start="2026-12-09", period_end="2026-12-09", currency="USD") == []
            with pytest.raises(DomainError, match="moeda incompatível"):
                db.reserve_budget(scope, **{**envelope, "currency": "BRL"}, amount="1", reservation_ref="campaign-brl", idempotency_key="budget-brl")
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_budget_observation_rejects_future_reading_fail_closed():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "budget-future-" + str(uuid4()), "account_id": "budget-future-account", "marketplace_id": "budget-future-market"}
    db = PostgresPersistence(dsn)
    envelope = {"envelope_ref": "ads-future", "period_start": "2026-12-09", "period_end": "2026-12-09", "currency": "USD", "limit_amount": "100", "policy_revision": "policy-future", "actor_id": "finance-future"}
    try:
        with db:
            db.migrate()
            with pytest.raises(DomainError, match="futuro"):
                db.save_budget_envelope(scope, **{**envelope, "observed_spend": "10",
                    "observed_spend_at": datetime.now(timezone.utc) + timedelta(minutes=5)})
            db.save_budget_envelope(scope, **envelope)
            with pytest.raises(DomainError, match="futuro"):
                db.update_budget_observation(scope, envelope_ref="ads-future", period_start="2026-12-09",
                    period_end="2026-12-09", currency="USD", observed_spend="10", pending_estimate="5",
                    observed_spend_status="known", observed_spend_at=datetime.now(timezone.utc) + timedelta(minutes=5),
                    spend_tolerance_seconds=3600, native_limit_verified=True, expected_version=1,
                    actor_id="finance-future")
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()


@pytest.mark.integration
def test_budget_unknown_reading_exposes_spend_unknown_risk():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "budget-unknown-" + str(uuid4()), "account_id": "budget-unknown-account", "marketplace_id": "budget-unknown-market"}
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            db.save_budget_envelope(scope, envelope_ref="ads-unknown", period_start="2026-12-09",
                period_end="2026-12-09", currency="USD", limit_amount="100", pending_estimate="5",
                policy_revision="policy-unknown", actor_id="finance-unknown",
                observed_spend_status="unknown", native_limit_verified=True)
            envelope = db.get_budget_envelope(scope, envelope_ref="ads-unknown",
                period_start="2026-12-09", period_end="2026-12-09", currency="USD")
            assert envelope["monitoring_status"] == "unknown"
            assert envelope["increase_blocked"] is True
            assert envelope["risk_reasons"] == ["spend_unknown"]
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
