from __future__ import annotations

from types import SimpleNamespace

from team_amazon.api_service import WorkerPlatform


class ExportBackend:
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
