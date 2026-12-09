"""Local notification contracts for SPEC-24.

The module deliberately stops at preparation and reconciliation.  It does not
send a message, call a provider, or grant access to a source object.  A caller
must provide the already-authorized context for every read/command.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


class NotificationError(ValueError):
    """Stable local validation code; provider details are never exposed."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_SEVERITY = {"info": 1, "notice": 2, "warning": 3, "critical": 4}
_DELIVERY = {"pending", "delivered", "failed", "suppressed", "expired", "unknown"}
_CHANNELS = {"internal", "email", "sms", "webhook"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise NotificationError(code)
    return value.strip()


def _refs(value: Any, code: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise NotificationError(code)
    result = [item.strip() for item in value if isinstance(item, str) and item.strip()]
    if len(result) != len(list(value)):
        raise NotificationError(code)
    return list(dict.fromkeys(result))


def _same_context(item: Mapping[str, Any], context: Mapping[str, Any]) -> bool:
    """Scope matching is deny-by-default for supplied dimensions."""
    for key in ("account_id", "marketplace_id", "operation_id"):
        expected = context.get(key)
        if expected is not None and item.get(key) != expected:
            return False
    return True


def _iso(value: Any, code: str = "occurred_at_required") -> str:
    text = _text(value, code)
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise NotificationError("timestamp_invalid") from None
    return text


def create_notification(event: Mapping[str, Any], *, context: Mapping[str, Any],
                        authorized: bool = True,
                        access_checker: Callable[[str], bool] | None = None) -> dict[str, Any] | None:
    """Create an internal notification only when object access is authorized.

    Returning ``None`` for an inaccessible event is intentional: callers must
    not learn the event's title, object or account through an access denial.
    """
    if not isinstance(event, Mapping) or not isinstance(context, Mapping):
        raise NotificationError("event_context_required")
    if not authorized or not _same_context(event, context):
        return None
    object_ref = _text(event.get("object_ref"), "object_ref_required")
    if access_checker is not None:
        try:
            allowed = bool(access_checker(object_ref))
        except Exception:
            allowed = False
        if not allowed:
            return None
    event_id = _text(event.get("event_id"), "event_id_required")
    event_type = _text(event.get("event_type"), "event_type_required")
    severity = event.get("severity", "notice")
    if severity not in _SEVERITY:
        raise NotificationError("severity_invalid")
    recipients = _refs(event.get("recipient_ids"), "recipient_ids_invalid")
    if not recipients:
        raise NotificationError("recipient_ids_required")
    return {
        "notification_id": _text(event.get("notification_id", event_id), "notification_id_required"),
        "event_id": event_id,
        "event_type": event_type,
        "severity": severity,
        "title": _text(event.get("title"), "title_required"),
        "object_ref": object_ref,
        "occurred_at": _iso(event.get("occurred_at")),
        "account_id": event.get("account_id", context.get("account_id")),
        "marketplace_id": event.get("marketplace_id", context.get("marketplace_id")),
        "operation_id": event.get("operation_id", context.get("operation_id")),
        "recipient_ids": recipients,
        "read": bool(event.get("read", False)),
        "read_at": event.get("read_at"),
        "delivery_status": event.get("delivery_status", "pending")
        if event.get("delivery_status", "pending") in _DELIVERY else "pending",
        "delivery_attempts": int(event.get("delivery_attempts", 0))
        if isinstance(event.get("delivery_attempts", 0), int) and not isinstance(event.get("delivery_attempts", 0), bool)
        and event.get("delivery_attempts", 0) >= 0 else 0,
        "group_key": event.get("group_key") or f"{event_type}:{object_ref}",
        "evidence_refs": _refs(event.get("evidence_refs"), "evidence_refs_invalid"),
    }


def list_notifications(notifications: Sequence[Mapping[str, Any]], *, context: Mapping[str, Any],
                       filters: Mapping[str, Any] | None = None, cursor: int = 0,
                       limit: int = 50) -> dict[str, Any]:
    """List scoped notifications with deterministic cursor pagination."""
    if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
        raise NotificationError("cursor_invalid")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise NotificationError("limit_invalid")
    filters = filters or {}
    if not isinstance(filters, Mapping):
        raise NotificationError("filters_invalid")
    selected: list[dict[str, Any]] = []
    for item in notifications:
        if not isinstance(item, Mapping) or not _same_context(item, context):
            continue
        recipients = item.get("recipient_ids", [])
        actor = context.get("actor_id")
        if actor is not None and actor not in recipients:
            continue
        if filters.get("severity") is not None and item.get("severity") != filters["severity"]:
            continue
        if filters.get("unread") is True and item.get("read") is True:
            continue
        if filters.get("event_type") is not None and item.get("event_type") != filters["event_type"]:
            continue
        if filters.get("delivery_status") is not None:
            status = filters["delivery_status"]
            if status not in _DELIVERY:
                raise NotificationError("delivery_status_invalid")
            if item.get("delivery_status") != status:
                continue
        selected.append(deepcopy(dict(item)))
    selected.sort(key=lambda item: (item.get("occurred_at", ""), item.get("notification_id", "")), reverse=True)
    page = selected[cursor: cursor + limit]
    next_cursor = cursor + len(page) if cursor + len(page) < len(selected) else None
    return {"items": page, "next_cursor": next_cursor, "total": len(selected)}


def group_notifications(notifications: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Collapse repeats while retaining event history and highest severity."""
    groups: dict[str, dict[str, Any]] = {}
    for raw in notifications:
        if not isinstance(raw, Mapping):
            raise NotificationError("notification_invalid")
        key = _text(raw.get("group_key"), "group_key_required")
        item = groups.setdefault(key, {"group_key": key, "event_ids": [], "count": 0,
                                       "severity": "info", "unread": False, "latest": None,
                                       "material_change": False})
        event_id = _text(raw.get("event_id"), "event_id_required")
        if event_id not in item["event_ids"]:
            item["event_ids"].append(event_id)
        item["count"] += 1
        if _SEVERITY.get(raw.get("severity"), 0) > _SEVERITY[item["severity"]]:
            item["severity"] = raw["severity"]
            item["material_change"] = True
        item["unread"] = item["unread"] or not bool(raw.get("read", False))
        if item["latest"] is None or str(raw.get("occurred_at", "")) > str(item["latest"].get("occurred_at", "")):
            item["latest"] = deepcopy(dict(raw))
    return list(groups.values())


def mark_read(notification: Mapping[str, Any], *, actor_id: str, context: Mapping[str, Any],
              read_at: str | None = None) -> dict[str, Any]:
    """Mark read idempotently after rechecking both actor and object scope."""
    if not isinstance(notification, Mapping) or not _same_context(notification, context):
        raise NotificationError("notification_not_found")
    actor_id = _text(actor_id, "actor_required")
    if actor_id not in notification.get("recipient_ids", []):
        raise NotificationError("notification_not_found")
    result = deepcopy(dict(notification))
    result["read"] = True
    result["read_at"] = read_at or datetime.now(timezone.utc).isoformat()
    return result


def save_preference(preferences: Mapping[str, Mapping[str, Any]], input_data: Mapping[str, Any], *,
                    expected_version: int | None = None) -> dict[str, Any]:
    """Validate a preference; external channels remain inactive without proof."""
    if not isinstance(preferences, Mapping) or not isinstance(input_data, Mapping):
        raise NotificationError("preference_required")
    preference_id = _text(input_data.get("preference_id"), "preference_id_required")
    channel = input_data.get("channel", "internal")
    if channel not in _CHANNELS:
        raise NotificationError("channel_invalid")
    current = preferences.get(preference_id)
    if expected_version is not None:
        if not isinstance(expected_version, int) or isinstance(expected_version, bool):
            raise NotificationError("preference_version_invalid")
        if current is not None and current.get("version") != expected_version:
            raise NotificationError("preference_version_conflict")
    external = channel != "internal"
    configured = input_data.get("destination_configured") is True
    authorized = input_data.get("authorized") is True
    missing = []
    if external and not configured:
        missing.append("destination_configuration")
    if external and not authorized:
        missing.append("recipient_authorization")
    return {"preference_id": preference_id, "channel": channel, "recipient_id": _text(input_data.get("recipient_id"), "recipient_required"),
            "enabled": bool(input_data.get("enabled", True)) and not missing,
            "status": "active" if not missing else "pending", "missing_data": missing,
            "frequency": input_data.get("frequency", "immediate"), "version": (current or {}).get("version", 0) + 1}


def prepare_delivery(notification: Mapping[str, Any], *, recipient_id: str, channel: str,
                     context: Mapping[str, Any], authorized: bool, configured: bool = True) -> dict[str, Any]:
    """Prepare, but never dispatch, a delivery after an access recheck."""
    if not isinstance(notification, Mapping) or not _same_context(notification, context):
        return {"status": "suppressed", "reason": "access_revoked", "content": None}
    recipient_id = _text(recipient_id, "recipient_required")
    if recipient_id not in notification.get("recipient_ids", []) or not authorized:
        return {"status": "suppressed", "reason": "recipient_not_authorized", "content": None}
    if channel not in _CHANNELS:
        raise NotificationError("channel_invalid")
    if channel != "internal" and not configured:
        return {"status": "suppressed", "reason": "channel_not_configured", "content": None}
    return {"status": "pending", "notification_id": notification.get("notification_id"),
            "recipient_id": recipient_id, "channel": channel,
            "content": {"title": notification.get("title"), "object_ref": notification.get("object_ref")}}


def reconcile_delivery(attempt: Mapping[str, Any], *, provider_status: str | None,
                       idempotency_supported: bool = True) -> dict[str, Any]:
    """Keep provider timeout distinct from confirmed failure/success."""
    if not isinstance(attempt, Mapping):
        raise NotificationError("delivery_attempt_required")
    status_map = {"accepted": "delivered", "delivered": "delivered", "failed": "failed",
                  "suppressed": "suppressed", "expired": "expired"}
    if provider_status is None or provider_status == "timeout":
        return {"status": "unknown", "retry": False if not idempotency_supported else "reconcile_first",
                "notification_id": attempt.get("notification_id")}
    status = status_map.get(provider_status)
    if status is None:
        raise NotificationError("provider_status_unknown")
    return {"status": status, "retry": status == "failed" and idempotency_supported,
            "notification_id": attempt.get("notification_id")}


__all__ = ["NotificationError", "create_notification", "list_notifications", "group_notifications",
           "mark_read", "save_preference", "prepare_delivery", "reconcile_delivery"]
