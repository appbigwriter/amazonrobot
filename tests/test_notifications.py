from team_amazon.notifications import (
    NotificationError, create_notification, group_notifications, list_notifications,
    mark_read, prepare_delivery, reconcile_delivery, save_preference,
)


SCOPE = {"account_id": "acct-1", "marketplace_id": "A2Q3Y263D00KWC", "actor_id": "u-1"}


def event(**overrides):
    value = {
        "event_id": "ev-1", "event_type": "approval_pending", "severity": "warning",
        "title": "Review required", "object_ref": "case-1", "occurred_at": "2026-12-09T10:00:00Z",
        "account_id": "acct-1", "marketplace_id": "A2Q3Y263D00KWC", "recipient_ids": ["u-1"],
        "evidence_refs": ["e-1"],
    }
    value.update(overrides)
    return value


def test_inaccessible_event_is_not_disclosed_and_scoping_is_denied_by_default():
    assert create_notification(event(title="secret"), context={**SCOPE, "account_id": "other"}) is None
    assert create_notification(event(title="secret"), context=SCOPE, access_checker=lambda _: False) is None


def test_internal_event_is_created_and_listing_filters_recipient_and_scope():
    item = create_notification(event(), context=SCOPE)
    other = create_notification(event(event_id="ev-2", account_id="acct-2", recipient_ids=["u-1"]), context={"account_id": "acct-2", "actor_id": "u-1"})
    assert item["delivery_status"] == "pending"
    result = list_notifications([item, other], context=SCOPE, filters={"unread": True})
    assert [row["event_id"] for row in result["items"]] == ["ev-1"]
    pending = list_notifications([item], context=SCOPE, filters={"delivery_status": "pending"})
    assert [row["event_id"] for row in pending["items"]] == ["ev-1"]
    assert list_notifications([item], context=SCOPE, filters={"delivery_status": "unknown"})["items"] == []
    try:
        list_notifications([item], context=SCOPE, filters={"delivery_status": "bogus"})
    except NotificationError as exc:
        assert exc.code == "delivery_status_invalid"
    else:
        raise AssertionError("invalid delivery status was accepted")


def test_grouping_keeps_history_and_surfaces_severity_escalation():
    first = create_notification(event(), context=SCOPE)
    second = create_notification(event(event_id="ev-2", severity="critical", occurred_at="2026-12-09T11:00:00Z"), context=SCOPE)
    grouped = group_notifications([first, second])[0]
    assert grouped["count"] == 2
    assert grouped["event_ids"] == ["ev-1", "ev-2"]
    assert grouped["severity"] == "critical" and grouped["material_change"] is True


def test_mark_read_is_idempotent_but_requires_recipient_scope():
    item = create_notification(event(), context=SCOPE)
    read = mark_read(item, actor_id="u-1", context=SCOPE, read_at="2026-12-09T12:00:00Z")
    assert mark_read(read, actor_id="u-1", context=SCOPE, read_at="2026-12-09T12:00:00Z")["read"] is True
    try:
        mark_read(item, actor_id="u-2", context=SCOPE)
    except NotificationError as exc:
        assert exc.code == "notification_not_found"
    else:
        raise AssertionError("unauthorized recipient was accepted")


def test_external_preference_stays_pending_without_config_and_authorization():
    result = save_preference({}, {"preference_id": "p-1", "channel": "email", "recipient_id": "u-1"})
    assert result["status"] == "pending" and result["enabled"] is False
    assert set(result["missing_data"]) == {"destination_configuration", "recipient_authorization"}


def test_preference_version_conflict_does_not_overwrite():
    try:
        save_preference({"p-1": {"version": 2}}, {"preference_id": "p-1", "recipient_id": "u-1"}, expected_version=1)
    except NotificationError as exc:
        assert exc.code == "preference_version_conflict"
    else:
        raise AssertionError("stale preference was accepted")


def test_delivery_rechecks_access_and_never_returns_protected_content_when_revoked():
    item = create_notification(event(), context=SCOPE)
    blocked = prepare_delivery(item, recipient_id="u-1", channel="internal", context={"account_id": "other"}, authorized=True)
    assert blocked == {"status": "suppressed", "reason": "access_revoked", "content": None}
    prepared = prepare_delivery(item, recipient_id="u-1", channel="internal", context=SCOPE, authorized=True)
    assert prepared["status"] == "pending" and prepared["content"]["object_ref"] == "case-1"


def test_timeout_is_unknown_and_failed_retry_requires_idempotency():
    assert reconcile_delivery({"notification_id": "n-1"}, provider_status="timeout")["status"] == "unknown"
    retry = reconcile_delivery({"notification_id": "n-1"}, provider_status="failed")
    assert retry["status"] == "failed" and retry["retry"] is True
