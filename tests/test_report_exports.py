import pytest

from team_amazon.report_exports import ReportExportError, complete_export, download_export, request_export


SCOPE = {"account_id": "acct-1", "marketplace_id": "mkt-1"}


def job(**overrides):
    value = {"export_id": "exp-1", "report_id": "report-1", "scope": SCOPE, "actor_id": "auditor-1",
             "requested_at": "2026-12-09T12:00:00Z", "ttl_seconds": 900}
    value.update(overrides)
    return request_export(**value)


def test_export_job_has_scope_expiry_and_no_artifact_before_generation():
    result = job()
    assert result["status"] == "requested"
    assert result["artifact_ref"] is None
    assert result["scope"] == SCOPE


def test_completed_export_is_ready_only_before_expiry():
    ready = complete_export(job(), artifact_ref="artifact-1", generated_at="2026-12-09T12:01:00Z")
    assert ready["status"] == "ready"
    downloaded = download_export(ready, context=SCOPE, access_allowed=True, now="2026-12-09T12:02:00Z")
    assert downloaded["status"] == "ready"
    assert downloaded["artifact_ref"] == "artifact-1" and downloaded["secrets_included"] is False


def test_revoked_or_foreign_context_is_denied_without_artifact_reflection():
    ready = complete_export(job(), artifact_ref="artifact-secret", generated_at="2026-12-09T12:01:00Z")
    denied = download_export(ready, context={"account_id": "other", "marketplace_id": "mkt-1"}, access_allowed=True,
                             now="2026-12-09T12:02:00Z")
    assert denied["status"] == "access_denied" and denied["artifact_ref"] is None
    revoked = download_export(ready, context=SCOPE, access_allowed=False, now="2026-12-09T12:02:00Z")
    assert revoked["status"] == "access_denied" and revoked["artifact_ref"] is None


def test_expiry_prevents_download_and_generation_after_deadline():
    ready = complete_export(job(ttl_seconds=60), artifact_ref="a", generated_at="2026-12-09T12:00:30Z")
    expired = download_export(ready, context=SCOPE, access_allowed=True, now="2026-12-09T12:01:00Z")
    assert expired["status"] == "expired"
    late = complete_export(job(ttl_seconds=60), artifact_ref="a", generated_at="2026-12-09T12:02:00Z")
    assert late["status"] == "expired" and late["artifact_ref"] is None


def test_not_ready_job_does_not_download():
    result = download_export(job(), context=SCOPE, access_allowed=True, now="2026-12-09T12:01:00Z")
    assert result["status"] == "not_ready" and result["artifact_ref"] is None


def test_download_rejects_malformed_persisted_scope_and_counter():
    ready = complete_export(job(), artifact_ref="a", generated_at="2026-12-09T12:01:00Z")
    with pytest.raises(ReportExportError, match="export_scope_invalid"):
        download_export({**ready, "scope": None}, context=SCOPE, access_allowed=True, now="2026-12-09T12:02:00Z")
    with pytest.raises(ReportExportError, match="download_count_invalid"):
        download_export({**ready, "download_count": "1"}, context=SCOPE, access_allowed=True, now="2026-12-09T12:02:00Z")


def test_request_export_rejects_blank_or_null_scope_values():
    with pytest.raises(ReportExportError, match="export_scope_required"):
        job(scope={"account_id": " "})
    with pytest.raises(ReportExportError, match="export_scope_required"):
        job(scope={"account_id": None})


@pytest.mark.parametrize("overrides,code", [
    ({"scope": {}}, "export_scope_required"),
    ({"ttl_seconds": 30}, "ttl_invalid"),
    ({"requested_at": "later"}, "requested_at_required_invalid"),
])
def test_export_request_shapes_are_rejected(overrides, code):
    with pytest.raises(ReportExportError, match=code):
        job(**overrides)
