"""Authorized report export-job contract (SPEC-21 US-21-04)."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from typing import Any


class ReportExportError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReportExportError(code)
    return value.strip()


def _instant(value: Any, code: str) -> datetime:
    text = _text(value, code)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ReportExportError(f"{code}_invalid") from None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _scope(value: Any, code: str) -> dict[str, Any]:
    if not isinstance(value, Mapping) or not value:
        raise ReportExportError(code)
    normalized: dict[str, Any] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not key.strip() or item is None:
            raise ReportExportError(code)
        normalized[key.strip()] = item.strip() if isinstance(item, str) else item
        if isinstance(item, str) and not item.strip():
            raise ReportExportError(code)
    return normalized


def request_export(*, export_id: str, report_id: str, scope: Mapping[str, Any], actor_id: str,
                   requested_at: str, ttl_seconds: int = 900) -> dict[str, Any]:
    """Create metadata for an export; generation/download remain separate."""
    export_id = _text(export_id, "export_id_required")
    report_id = _text(report_id, "report_id_required")
    actor_id = _text(actor_id, "actor_id_required")
    scope = _scope(scope, "export_scope_required")
    requested = _instant(requested_at, "requested_at_required")
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 60 <= ttl_seconds <= 86_400:
        raise ReportExportError("ttl_invalid")
    expires = requested + timedelta(seconds=ttl_seconds)
    return {"export_id": export_id, "report_id": report_id, "scope": dict(scope), "actor_id": actor_id,
            "requested_at": requested.isoformat(), "expires_at": expires.isoformat(), "status": "requested",
            "artifact_ref": None, "download_count": 0, "external_mutation": "not_executed"}


def complete_export(job: Mapping[str, Any], *, artifact_ref: str, generated_at: str) -> dict[str, Any]:
    """Mark metadata ready; the artifact itself is owned by a separate service."""
    if not isinstance(job, Mapping):
        raise ReportExportError("export_job_required")
    if job.get("status") not in {"requested", "generating"}:
        raise ReportExportError("export_not_generating")
    generated = _instant(generated_at, "generated_at_required")
    expires = _instant(job.get("expires_at"), "expires_at_required")
    if generated >= expires:
        return {**dict(job), "status": "expired", "artifact_ref": None, "external_mutation": "not_executed"}
    artifact_ref = _text(artifact_ref, "artifact_ref_required")
    return {**dict(job), "status": "ready", "artifact_ref": artifact_ref,
            "generated_at": generated.isoformat(), "external_mutation": "not_executed"}


def download_export(job: Mapping[str, Any], *, context: Mapping[str, Any], access_allowed: bool,
                    now: str) -> dict[str, Any]:
    """Revalidate scope immediately before download and return metadata only."""
    if not isinstance(job, Mapping) or not isinstance(context, Mapping):
        raise ReportExportError("download_inputs_required")
    job_scope = _scope(job.get("scope"), "export_scope_invalid")
    download_count = job.get("download_count", 0)
    if isinstance(download_count, bool) or not isinstance(download_count, int) or download_count < 0:
        raise ReportExportError("download_count_invalid")
    current = _instant(now, "download_at_required")
    expires = _instant(job.get("expires_at"), "expires_at_required")
    if not access_allowed or any(context.get(key) != value for key, value in job_scope.items()):
        return {"status": "access_denied", "export_id": job.get("export_id"), "artifact_ref": None}
    if job.get("status") != "ready":
        return {"status": "not_ready", "export_id": job.get("export_id"), "artifact_ref": None}
    if current >= expires:
        return {"status": "expired", "export_id": job.get("export_id"), "artifact_ref": None}
    return {"status": "ready", "export_id": job.get("export_id"), "artifact_ref": job.get("artifact_ref"),
            "download_count": download_count + 1, "scope": dict(job_scope),
            "secrets_included": False, "external_mutation": "not_executed"}


__all__ = ["ReportExportError", "request_export", "complete_export", "download_export"]
