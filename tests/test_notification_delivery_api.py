from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError


SCOPE = {"operation_id": "notify-delivery-op", "account_id": "notify-delivery-account", "marketplace_id": "notify-delivery-market"}


class NotificationBackend:
    def __init__(self) -> None:
        self.audit = []
        self.extra = None
        self.preference_frequency = "immediate"
        self.preference_quiet_hours = {}
        self.item = {"id": "notification-1", "operation_id": SCOPE["operation_id"],
                     "account_id": SCOPE["account_id"], "marketplace_id": SCOPE["marketplace_id"],
                     "recipient_id": "operator", "event_id": "event-1", "event_type": "approval_pending",
                     "severity": "warning", "title": "Review required", "object_ref": "case-1",
                     "occurred_at": "2026-12-09T10:00:00Z", "read": False,
                     "delivery_status": "pending", "delivery_attempts": 0,
                     "group_key": "approval_pending:case-1", "evidence_refs": [],
                     "recipient_ids": ["operator"], "version": 1}

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)

    def list_audit_page(self, _context, *, limit=50, cursor=None, object_type=None,
                        object_id=None, **_filters):
        if cursor is not None and not str(cursor).isdigit():
            raise DomainError("cursor_invalid", "Cursor inválido.")
        events = [dict(event, id=f"audit-{index}", occurred_at=f"2026-12-09T10:0{index}:00Z")
                  for index, event in enumerate(self.audit)
                  if (object_type is None or event.get("object_type") == object_type)
                  and (object_id is None or event.get("object_id") == object_id)]
        return {"items": events[:limit], "next_cursor": None, "coverage": "complete"}

    def list_notifications(self, _context, *, recipient_id, unread_only=False,
                           severity=None, event_type=None, delivery_status=None, cursor=0, limit=50):
        if recipient_id != self.item["recipient_id"]:
            return {"items": [], "next_cursor": None, "total": 0}
        items = [self.item] + ([self.extra] if self.extra else [])
        if delivery_status is not None:
            items = [item for item in items if item.get("delivery_status") == delivery_status]
        return {"items": items, "next_cursor": None, "total": len(items)}

    def get_notification_preferences(self, _context, *, recipient_id):
        return {"recipient_id": recipient_id, "channels": {"internal": True, "email": False},
                "frequency": self.preference_frequency, "quiet_hours": self.preference_quiet_hours,
                "version": 1}

    def reconcile_notification_delivery(self, _context, notification_id, *, recipient_id,
                                        provider_status, expected_version=None):
        assert notification_id == self.item["id"] and recipient_id == "operator"
        status = "unknown" if provider_status in (None, "unknown", "timeout") else ("delivered" if provider_status in {"accepted", "delivered"} else provider_status)
        return {**self.item, "id": notification_id, "delivery_status": status,
                "delivery_attempts": self.item["delivery_attempts"] + 1,
                "version": self.item["version"] + 1,
                "reconciliation": {"status": status, "retry": "reconcile_first" if status == "unknown" else False,
                                    "notification_id": notification_id}}

    def mark_notification_read(self, _context, notification_id, *, recipient_id, expected_version=None):
        assert notification_id == self.item["id"] and recipient_id == "operator"
        return {**self.item, "id": notification_id, "read": True, "version": 2}


def _configure() -> None:
    os.environ.update({
        "AUTHORITY_OPERATOR_TOKEN": "notify-delivery-token",
        "AUTHORITY_OPERATOR_OPERATIONS": SCOPE["operation_id"],
        "AUTHORITY_OPERATOR_ACCOUNTS": SCOPE["account_id"],
        "AUTHORITY_OPERATOR_MARKETPLACES": SCOPE["marketplace_id"],
    })


def test_delivery_preview_rechecks_recipient_and_suppresses_unconfigured_external_channel():
    _configure()
    backend = NotificationBackend()
    client = TestClient(create_app(WorkerPlatform(backend)))
    headers = {"Authorization": "Bearer notify-delivery-token"}
    internal = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                           json={"context": SCOPE, "channel": "internal"})
    assert internal.status_code == 200, internal.text
    assert internal.json()["status"] == "pending"
    assert internal.json()["configured"] is True
    assert internal.json()["external_mutation"] == "not_executed"
    assert any(item["action"] == "notification:delivery-preview" and item["result"] == "pending"
               for item in backend.audit)

    backend.preference_frequency = "digest"
    digest = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                         json={"context": SCOPE, "channel": "internal"})
    assert digest.status_code == 200, digest.text
    assert digest.json()["status"] == "pending"
    assert digest.json()["reason"] == "queued_digest"
    assert digest.json()["frequency"] == "digest"
    assert digest.json()["content"]["title"] == "Review required"
    backend.preference_frequency = "immediate"

    delivery_history = client.get("/api/notifications/notification-1/delivery-history",
                                  headers=headers, params=SCOPE)
    assert delivery_history.status_code == 200, delivery_history.text
    assert delivery_history.json()["items"][0]["action"] == "notification:delivery-preview"
    assert any(item["action"] == "notification:delivery-history"
               and item["object_type"] == "notification_delivery_history" for item in backend.audit)
    foreign_delivery_history = client.get("/api/notifications/notification-1/delivery-history",
                                           headers=headers,
                                           params={**SCOPE, "account_id": "foreign-account"})
    assert foreign_delivery_history.status_code == 403
    missing_delivery_history = client.get("/api/notifications/missing-notification/delivery-history",
                                           headers=headers, params=SCOPE)
    assert missing_delivery_history.status_code == 404
    assert missing_delivery_history.json()["error"]["code"] == "notification_not_found"
    invalid_delivery_cursor = client.get("/api/notifications/notification-1/delivery-history",
                                         headers=headers, params={**SCOPE, "cursor": "not-a-cursor"})
    assert invalid_delivery_cursor.status_code == 400
    assert invalid_delivery_cursor.json()["error"]["code"] == "cursor_invalid"
    invalid_delivery_limit = client.get("/api/notifications/notification-1/delivery-history",
                                         headers=headers, params={**SCOPE, "limit": 101})
    assert invalid_delivery_limit.status_code == 422

    email = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                        json={"context": SCOPE, "channel": "email"})
    assert email.status_code == 200, email.text
    assert email.json()["status"] == "suppressed"
    assert email.json()["reason"] == "channel_not_configured"
    assert email.json()["content"] is None
    assert any(item["action"] == "notification:delivery-preview" and item["result"] == "suppressed"
               for item in backend.audit)

    backend.preference_frequency = "off"
    disabled = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                           json={"context": SCOPE, "channel": "internal"})
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["status"] == "suppressed"
    assert disabled.json()["reason"] == "preference_off"
    assert disabled.json()["content"] is None

    backend.preference_frequency = "immediate"
    quiet_start = datetime.now(timezone.utc)
    quiet_end = quiet_start + timedelta(minutes=2)
    backend.preference_quiet_hours = {"from": quiet_start.strftime("%H:%M"),
                                      "to": quiet_end.strftime("%H:%M")}
    quiet = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                        json={"context": SCOPE, "channel": "internal"})
    assert quiet.status_code == 200, quiet.text
    assert quiet.json()["status"] == "suppressed"
    assert quiet.json()["reason"] == "quiet_window"
    assert quiet.json()["content"] is None

    backend.preference_quiet_hours = {"from": "not-a-time"}
    invalid_policy = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                                 json={"context": SCOPE, "channel": "internal"})
    assert invalid_policy.status_code == 400, invalid_policy.text
    assert invalid_policy.json()["error"]["code"] == "notification_policy_invalid"

    listed = client.get("/api/notifications", headers=headers, params={**SCOPE, "unread": "true"})
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 1
    assert any(item["action"] == "notification:list" and item["metadata"]["total"] == 1
               for item in backend.audit)

    pending = client.get("/api/notifications", headers=headers,
                         params={**SCOPE, "delivery_status": "pending"})
    assert pending.status_code == 200, pending.text
    assert pending.json()["total"] == 1
    unknown = client.get("/api/notifications", headers=headers,
                         params={**SCOPE, "delivery_status": "unknown"})
    assert unknown.status_code == 200, unknown.text
    assert unknown.json()["total"] == 0

    backend.extra = {**backend.item, "id": "notification-2", "event_id": "event-2", "title": "Follow-up"}
    grouped = client.get("/api/notifications", headers=headers,
                         params={**SCOPE, "unread": "true", "grouped": "true"})
    assert grouped.status_code == 200, grouped.text
    assert grouped.json()["grouped"] is True
    assert grouped.json()["total"] == 1
    assert grouped.json()["items"][0]["event_ids"] == ["event-1", "event-2"]

    reconciled = client.post("/api/notifications/notification-1/delivery-reconcile", headers=headers,
                             json={"context": SCOPE, "provider_status": "timeout", "expected_version": 1})
    assert reconciled.status_code == 200, reconciled.text
    assert reconciled.json()["delivery_status"] == "unknown"
    assert reconciled.json()["reconciliation"]["retry"] == "reconcile_first"
    reconciled_history = client.get("/api/notifications/notification-1/delivery-history",
                                    headers=headers, params=SCOPE)
    assert reconciled_history.status_code == 200, reconciled_history.text
    history_items = reconciled_history.json()["items"]
    assert any(item["action"] == "notification:delivery-reconcile"
               and item["provider_status"] == "timeout" and item["version"] == 2
               for item in history_items)
    assert all("title" not in item and "content" not in item for item in history_items)

    read = client.post("/api/notifications/notification-1/read", headers=headers,
                       json={"context": SCOPE, "expected_version": 1})
    assert read.status_code == 200, read.text
    assert read.json()["read"] is True
    assert any(item["action"] == "notification:read" for item in backend.audit)

    preferences = client.get("/api/notifications/preferences", headers=headers, params=SCOPE)
    assert preferences.status_code == 200, preferences.text
    assert preferences.json()["version"] == 1
    assert any(item["action"] == "notification:preferences-read" for item in backend.audit)

    denied = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                         json={"context": {**SCOPE, "account_id": "foreign-account"}, "channel": "internal"})
    assert denied.status_code == 403

