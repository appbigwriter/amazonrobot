"""Context-bound PostgreSQL roundtrip for the SPEC-24 internal center."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest

from team_amazon.contracts import ConflictError, DomainError
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    value = os.environ.get("DATABASE_URL")
    if value:
        return value
    env_file = Path(__file__).parents[1] / ".env"
    if not env_file.exists():
        return None
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


@pytest.mark.integration
def test_notifications_and_preferences_are_scoped_and_versioned():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    context = {"operation_id": "notification-test-" + str(uuid4()), "account_id": "notification-account", "marketplace_id": "notification-market"}
    foreign = {**context, "account_id": "foreign-account"}
    db = PostgresPersistence(dsn)
    try:
        with db:
            assert set(db.migrate()).issubset({"001_custom_amazonrobot.sql", "002_onboarding_sessions.sql", "003_runtime_governance.sql", "004_conceptual_domain.sql"})
            event = {"event_id": "approval-1", "event_type": "approval_pending", "severity": "warning",
                     "title": "Review required", "object_ref": "case-1", "occurred_at": "2026-12-09T10:00:00Z",
                     "evidence_refs": ["ev-1"], "group_key": "approval:case-1"}
            item = db.create_notification(context, event=event, recipient_id="operator-1", idempotency_key="notification-once")
            repeated = db.create_notification(context, event={**event, "title": "Should not replace"}, recipient_id="operator-1", idempotency_key="notification-once")
            assert repeated["id"] == item["id"] and repeated["title"] == item["title"]
            assert db.get_notification(context, item["id"], recipient_id="operator-1")["id"] == item["id"]
            assert db.get_notification(foreign, item["id"], recipient_id="operator-1") is None
            assert db.list_notifications(foreign, recipient_id="operator-1")["items"] == []
            assert db.list_notifications(context, recipient_id="operator-1", unread_only=True)["total"] == 1
            delivery = db.create_notification(context, event={**event, "event_id": "approval-delivery"},
                                               recipient_id="operator-1", idempotency_key="notification-delivery-once")
            reconciled = db.reconcile_notification_delivery(
                context, delivery["id"], recipient_id="operator-1", provider_status="timeout", expected_version=1)
            assert reconciled["delivery_status"] == "unknown"
            assert reconciled["delivery_attempts"] == 1 and reconciled["version"] == 2
            with pytest.raises(ConflictError):
                db.reconcile_notification_delivery(
                    context, delivery["id"], recipient_id="operator-1", provider_status="failed", expected_version=1)
            read = db.mark_notification_read(context, item["id"], recipient_id="operator-1", expected_version=1)
            assert read["read"] is True and read["version"] == 2
            assert item["id"] not in {
                row["id"] for row in db.list_notifications(context, recipient_id="operator-1", unread_only=True)["items"]
            }
            assert db.mark_notification_read(context, item["id"], recipient_id="operator-1", expected_version=2)["version"] == 2
            with pytest.raises(DomainError, match="não encontrada"):
                db.mark_notification_read(foreign, item["id"], recipient_id="operator-1", expected_version=1)
            with pytest.raises(ConflictError):
                db.mark_notification_read(context, item["id"], recipient_id="operator-1", expected_version=1)

            defaults = db.get_notification_preferences(context, recipient_id="operator-1")
            assert defaults["version"] == 0 and defaults["channels"]["internal"] is True
            prefs = db.update_notification_preferences(context, recipient_id="operator-1",
                                                       channels={"internal": True, "email": True},
                                                       frequency="digest", quiet_hours={"from": "22:00", "to": "07:00"},
                                                       expected_version=0, actor_id="operator-1")
            assert prefs["version"] == 1 and prefs["channels"]["email"] is False
            assert prefs["requested_channels"]["email"] is True and prefs["pending_reasons"]
            with pytest.raises(ConflictError):
                db.update_notification_preferences(context, recipient_id="operator-1",
                                                   channels={"internal": False}, expected_version=0, actor_id="operator-1")
            with pytest.raises(DomainError, match="Canais"):
                db.update_notification_preferences(context, recipient_id="operator-1", channels={"pager": True}, actor_id="operator-1")
            assert db.get_notification_preferences(foreign, recipient_id="operator-1")["version"] == 0
    finally:
        with db:
            with db._scoped(context) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.notifications WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (context["operation_id"], context["account_id"], context["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.notification_preferences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (context["operation_id"], context["account_id"], context["marketplace_id"]))
    db.close()
