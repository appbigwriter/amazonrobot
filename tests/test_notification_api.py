"""HTTP contract for the persisted internal notification center."""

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


@pytest.mark.integration
def test_notification_routes_use_authenticated_recipient_and_context():
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    dsn = cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "notification-api-" + str(uuid4()), "account_id": "notification-api-account", "marketplace_id": "notification-api-market"}
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"], "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"], "AUTHORITY_OPERATOR_TOKEN": "notification-api-token", "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"], "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"], "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    body = {"context": scope, "event_id": "approval-api-1", "event_type": "approval_pending", "severity": "warning", "title": "Review required", "object_ref": "case-api-1", "occurred_at": "2026-12-09T10:00:00Z", "idempotency_key": "api-notification-once"}
    try:
        with db:
            db.migrate()
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": "Bearer notification-api-token"}
            denied_recipient = client.post("/api/notifications", json={**body, "event_id": "approval-api-denied", "recipient_id": "another-user"}, headers=headers)
            assert denied_recipient.status_code == 403
            created = client.post("/api/notifications", json=body, headers=headers)
            assert created.status_code == 201, created.text
            notification = created.json()
            listed = client.get("/api/notifications", params={**scope, "unread": "true"}, headers=headers)
            assert listed.status_code == 200 and listed.json()["total"] == 1
            preferences = client.get("/api/notifications/preferences", params=scope, headers=headers)
            assert preferences.status_code == 200 and preferences.json()["version"] == 0
            saved = client.put("/api/notifications/preferences", json={"context": scope, "channels": {"internal": True, "email": True}, "frequency": "digest"}, headers=headers)
            assert saved.status_code == 200 and saved.json()["channels"]["email"] is False
            stale_preferences = client.put("/api/notifications/preferences", json={
                "context": scope, "channels": {"internal": True}, "frequency": "immediate",
                "expected_version": 0}, headers=headers)
            assert stale_preferences.status_code == 409, stale_preferences.text
            preview = client.post(f"/api/notifications/{notification['id']}/delivery-preview",
                                  json={"context": scope, "channel": "internal"}, headers=headers)
            assert preview.status_code == 200 and preview.json()["status"] == "pending"
            assert preview.json()["reason"] == "queued_digest"
            delivery_history = client.get(f"/api/notifications/{notification['id']}/delivery-history",
                                          params=scope, headers=headers)
            assert delivery_history.status_code == 200
            assert delivery_history.json()["items"][0]["action"] == "notification:delivery-preview"
            reconciled = client.post(f"/api/notifications/{notification['id']}/delivery-reconcile",
                                     json={"context": scope, "provider_status": "timeout", "expected_version": 1},
                                     headers=headers)
            assert reconciled.status_code == 200 and reconciled.json()["delivery_status"] == "unknown"
            read = client.post(f"/api/notifications/{notification['id']}/read", json={"context": scope, "expected_version": 2}, headers=headers)
            assert read.status_code == 200 and read.json()["read"] is True
            assert client.get("/api/notifications", params={**scope, "unread": "true"}, headers=headers).json()["total"] == 0
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.notifications WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.notification_preferences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
