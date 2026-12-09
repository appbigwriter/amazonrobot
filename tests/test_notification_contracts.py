"""Fast, database-free checks for notification boundary contracts."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from team_amazon.api import NotificationPreferencesPayload
from team_amazon.notifications import NotificationError, create_notification, save_preference


def test_preferences_payload_defaults_to_internal_only_and_forbids_unknown_fields():
    context = {"operation_id": "op", "account_id": "acct", "marketplace_id": "market"}
    payload = NotificationPreferencesPayload(context=context)
    assert payload.channels == {"internal": True}
    with pytest.raises(ValidationError):
        NotificationPreferencesPayload(context=context, unsupported=True)


def test_external_preference_is_explicitly_pending_without_dispatch():
    result = save_preference({}, {"preference_id": "p", "channel": "email", "recipient_id": "u"})
    assert result["status"] == "pending" and result["enabled"] is False


def test_event_context_and_recipient_are_required_before_persistence():
    event = {"event_id": "e", "event_type": "failure", "severity": "critical", "title": "Failure",
             "object_ref": "case-1", "occurred_at": "2026-12-09T10:00:00Z", "account_id": "acct", "recipient_ids": ["u"]}
    assert create_notification(event, context={"operation_id": "op", "account_id": "acct", "marketplace_id": "market"}) is None
    with pytest.raises(NotificationError):
        create_notification({**event, "recipient_ids": []}, context={"account_id": "acct"})
