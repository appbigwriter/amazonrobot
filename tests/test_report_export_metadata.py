from __future__ import annotations

import os
from types import SimpleNamespace

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


class ExportBackend:
    def __init__(self):
        self.audit = []

    def get_export(self, _context, _export_id):
        return {
            "id": "export-1", "kind": "reports", "checksum": "checksum-1",
            "created_by": "reviewer-1", "created_at": "2026-12-09T10:00:00+00:00",
            "expires_at": "2026-12-09T10:15:00+00:00",
            "payload": {"schema": "team_amazon.report_export.v1",
                        "definitions": {"coverage": "complete", "causal_claim": False},
                        "report": {"report_id": "report-1", "period": {"from": "2026-12-01", "to": "2026-12-07"},
                                   "coverage": "partial", "causal_claim": True}},
        }

    def append_audit(self, _context, **kwargs):
        self.audit.append(kwargs)

    def list_evidences(self, _context):
        return []


def test_report_metadata_preserves_nested_period_coverage_and_safe_flags():
    platform = WorkerPlatform(ExportBackend())
    metadata = platform.get_export_metadata(SimpleNamespace(), "export-1")
    assert metadata == {
        "id": "export-1", "kind": "reports", "checksum": "checksum-1",
        "created_by": "reviewer-1", "created_at": "2026-12-09T10:00:00+00:00",
        "expires_at": "2026-12-09T10:15:00+00:00", "schema": "team_amazon.report_export.v1",
        "report_id": "report-1", "period": {"from": "2026-12-01", "to": "2026-12-07"},
        "item_count": 0, "coverage": "partial", "causal_claim": True,
        "external_mutation": False,
    }


def test_export_download_and_metadata_routes_audit_without_payload_details():
    scope = {"operation_id": "export-audit-op", "account_id": "export-audit-account", "marketplace_id": "export-audit-market"}
    os.environ.update({
        "AUTHORITY_OPERATOR_TOKEN": "export-audit-token",
        "AUTHORITY_OPERATOR_OPERATIONS": scope["operation_id"],
        "AUTHORITY_OPERATOR_ACCOUNTS": scope["account_id"],
        "AUTHORITY_OPERATOR_MARKETPLACES": scope["marketplace_id"],
    })
    backend = ExportBackend()
    client = TestClient(create_app(WorkerPlatform(backend)))
    headers = {"Authorization": "Bearer export-audit-token"}
    downloaded = client.get("/api/exports/export-1", params=scope, headers=headers)
    assert downloaded.status_code == 200, downloaded.text
    metadata = client.get("/api/exports/export-1/metadata", params=scope, headers=headers)
    assert metadata.status_code == 200, metadata.text
    actions = {(event["action"], event["object_id"]) for event in backend.audit}
    assert ("export:download", "export-1") in actions
    assert ("export:metadata-read", "export-1") in actions
    assert all("report" not in event.get("metadata", {}) for event in backend.audit)

    history = client.get("/api/reports/history", params=scope, headers=headers)
    assert history.status_code == 200, history.text
    assert history.json()["items"] == []
    assert ("report:history", "operator") in {
        (event["action"], event["object_id"]) for event in backend.audit}
