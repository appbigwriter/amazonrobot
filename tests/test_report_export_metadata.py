from __future__ import annotations

import os
import pytest
from types import SimpleNamespace

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.contracts import DomainError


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

    def list_exports(self, _context, *, kind=None, limit=50, cursor=0):
        items = [{"id": "export-1", "kind": "reports", "checksum": "checksum-1",
                  "created_by": "reviewer-1", "created_at": "2026-12-09T10:00:00+00:00",
                  "expires_at": "2026-12-09T10:15:00+00:00", "expired": False}]
        if kind is not None:
            items = [item for item in items if item["kind"] == kind]
        page = items[cursor:cursor + limit]
        return {"items": page, "next_cursor": None, "total": len(items), "coverage": "complete"}

    def list_evidences(self, _context):
        return []

    def create_evidence(self, _context, **kwargs):
        return {"id": "evidence-report-1", "checksum": kwargs["checksum"]}


class ReportHistoryBackend(ExportBackend):
    def list_evidences(self, _context):
        return [
            {"id": "report-1", "source_type": "manual:business_report", "source_ref": "first.csv",
             "checksum": "checksum-1", "collected_at": "2026-12-09T10:00:00Z",
             "metadata": {"period": {"from": "2026-12-01", "to": "2026-12-01"},
                          "rows": [{"sku": "SKU-1"}], "warnings": []}},
            {"id": "report-2", "source_type": "manual:business_report", "source_ref": "second.csv",
             "checksum": "checksum-2", "collected_at": "2026-12-08T10:00:00Z",
             "metadata": {"period": {"from": "2026-12-02", "to": "2026-12-02"},
                          "rows": [{"sku": "SKU-2"}], "warnings": ["delayed source"]}},
        ]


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
    listed = client.get("/api/exports", params={**scope, "kind": "reports"}, headers=headers)
    assert listed.status_code == 200, listed.text
    assert listed.json()["items"][0]["id"] == "export-1"
    assert listed.json()["items"][0]["expired"] is False
    assert listed.json()["total"] == 1
    foreign_list = client.get("/api/exports", params={**scope, "account_id": "foreign-account"}, headers=headers)
    assert foreign_list.status_code == 403
    invalid_cursor = client.get("/api/exports", params={**scope, "cursor": -1}, headers=headers)
    assert invalid_cursor.status_code == 422
    actions = {(event["action"], event["object_id"]) for event in backend.audit}
    assert ("export:download", "export-1") in actions
    assert ("export:metadata-read", "export-1") in actions
    assert ("export:list", "operator") in actions
    assert all("report" not in event.get("metadata", {}) for event in backend.audit)

    history = client.get("/api/reports/history", params=scope, headers=headers)
    assert history.status_code == 200, history.text
    assert history.json()["items"] == []
    invalid_history_limit = client.get("/api/reports/history", params={**scope, "limit": 101}, headers=headers)
    assert invalid_history_limit.status_code == 422
    invalid_history_cursor = client.get("/api/reports/history", params={**scope, "cursor": -1}, headers=headers)
    assert invalid_history_cursor.status_code == 422
    assert ("report:history", "operator") in {
        (event["action"], event["object_id"]) for event in backend.audit}

    comparison = client.post("/api/reports/compare", headers=headers, json={
        "context": scope, "report_id": "compare-1",
        "period": {"from": "2026-12-01", "to": "2026-12-07"},
        "baseline": {"metric_id": "orders", "scope": "acct/market", "period": "2026-11-24/2026-11-30",
                      "source_ref": "baseline", "observed_at": "2026-12-01T10:00:00Z", "status": "available",
                      "currency": "USD", "value": 10, "evidence_refs": []},
        "current": {"metric_id": "orders", "scope": "acct/market", "period": "2026-12-01/2026-12-07",
                     "source_ref": "current", "observed_at": "2026-12-08T10:00:00Z", "status": "available",
                     "currency": "USD", "value": 12, "evidence_refs": []},
        "metric_ref": "orders", "confounders": [], "evidence_refs": [],
    })
    assert comparison.status_code == 200, comparison.text
    assert ("report:compare", "compare-1") in {
        (event["action"], event["object_id"]) for event in backend.audit}

    csv_text = "sku,date,sessions\nSKU-1,2026-12-01,10\n"
    preview = client.post("/api/reports/preview", headers=headers,
                          json={"context": scope, "csv_text": csv_text})
    assert preview.status_code == 200, preview.text
    imported = client.post("/api/reports/import", headers=headers,
                           json={"context": scope, "csv_text": csv_text, "name": "ops.csv"})
    assert imported.status_code == 200, imported.text
    report_actions = {(event["action"], event["object_type"]) for event in backend.audit}
    assert ("report:preview", "report") in report_actions
    assert ("report:import", "report") in report_actions
    assert all("rows" not in event.get("metadata", {}) for event in backend.audit)


def test_report_export_rejects_evidence_outside_context_before_create():
    platform = WorkerPlatform(ExportBackend())
    context = SimpleNamespace(operation_id="op-1", account_id="acct-1", marketplace_id="market-1")
    with pytest.raises(DomainError) as exc:
        platform.create_report_export(context, report={
            "report_id": "report-foreign", "period": {"from": "2026-12-01", "to": "2026-12-07"},
            "evidence_refs": ["foreign-evidence"],
        }, actor_id="operator-1")
    assert exc.value.code == "evidence_scope_denied"


def test_report_history_is_bounded_paginated_and_aggregates_partial_coverage():
    scope = SimpleNamespace(operation_id="history-op", account_id="history-account", marketplace_id="history-market")
    platform = WorkerPlatform(ReportHistoryBackend())
    first = platform.report_history(scope, limit=1)
    assert first["total"] == 2
    assert len(first["items"]) == 1
    assert first["next_cursor"] == 1
    assert first["coverage"] == "partial"
    second = platform.report_history(scope, limit=1, cursor=1)
    assert len(second["items"]) == 1
    assert second["next_cursor"] is None
    with pytest.raises(DomainError) as invalid_limit:
        platform.report_history(scope, limit=101)
    assert invalid_limit.value.code == "invalid_limit"
