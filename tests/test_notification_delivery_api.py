from __future__ import annotations

import os

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {"operation_id": "notify-delivery-op", "account_id": "notify-delivery-account", "marketplace_id": "notify-delivery-market"}


class NotificationBackend:
    def __init__(self) -> None:
        self.audit = []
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

    def list_notifications(self, _context, *, recipient_id, unread_only=False,
                           severity=None, event_type=None, cursor=0, limit=50):
        if recipient_id != self.item["recipient_id"]:
            return {"items": [], "next_cursor": None, "total": 0}
        return {"items": [self.item], "next_cursor": None, "total": 1}

    def get_notification_preferences(self, _context, *, recipient_id):
        return {"recipient_id": recipient_id, "channels": {"internal": True, "email": False}, "version": 1}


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

    email = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                        json={"context": SCOPE, "channel": "email"})
    assert email.status_code == 200, email.text
    assert email.json()["status"] == "suppressed"
    assert email.json()["reason"] == "channel_not_configured"
    assert email.json()["content"] is None

    denied = client.post("/api/notifications/notification-1/delivery-preview", headers=headers,
                         json={"context": {**SCOPE, "account_id": "foreign-account"}, "channel": "internal"})
    assert denied.status_code == 403

