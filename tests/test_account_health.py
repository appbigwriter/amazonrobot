import pytest

from team_amazon.account_health import AccountHealthError, assess_account_health, verify_resolution


def facts(**overrides):
    value = {
        "account_id": "acct-1",
        "marketplace_id": "mkt-1",
        "observed_at": "2026-12-09T12:00:00Z",
        "access": True,
        "rules": [{"id": "rule-1", "applicability": "confirmed"}],
        "documents": {"doc-1": "received"},
        "notices": [{
            "id": "n-1", "type": "documentation", "classification": "confirmed", "severity": "high",
            "text": "Submit document", "source": "fixture:account", "observed_at": "2026-12-09T11:00:00Z",
            "scope": "account/acct-1", "evidence_refs": ["ev-1"], "rule_refs": ["rule-1"],
            "required_documents": ["doc-1"], "next_action": "Review document", "completion": "Notice cleared",
        }],
    }
    value.update(overrides)
    return value


def test_observed_notice_includes_source_scope_documents_and_no_send():
    result = assess_account_health(facts(support_draft_requested=True, support_subject="Review token=secret"))
    assert result["status"] == "completed"
    assert result["coverage"] == "observed"
    assert result["findings"][0]["evidence_refs"] == ["ev-1"]
    assert result["findings"][0]["send_status"] == "not_sent"
    assert result["support_draft"]["send_status"] == "not_sent"
    assert "secret" not in result["support_draft"]["subject"]


def test_no_access_never_claims_healthy_or_no_notices():
    result = assess_account_health(facts(access=False, notices=None))
    assert result["health_status"] == "unknown"
    assert result["coverage"] == "unavailable"
    assert result["status"] == "waiting_data"
    assert "account_notices_access" in result["missing_data"]
    assert "notices" in result["missing_data"]


def test_other_market_rule_and_missing_document_stay_pending():
    notice = facts()["notices"][0].copy()
    notice["required_documents"] = ["doc-missing"]
    result = assess_account_health(facts(
        rules=[{"id": "rule-1", "applicability": "other_marketplace"}],
        notices=[notice],
    ))
    assert result["status"] == "waiting_data"
    assert result["findings"][0]["classification"] == "unavailable"
    assert "document:doc-missing" in result["missing_data"]
    assert "rule:rule-1" in result["missing_data"]


def test_submitted_document_is_verifying_until_later_state_confirms():
    pending = verify_resolution({"status": "open"}, {"status": "submitted"}, evidence_refs=["ev-submit"], observed_at="2026-12-09T13:00:00Z")
    assert pending["status"] == "verifying"
    resolved = verify_resolution({"status": "submitted"}, {"status": "resolved"}, evidence_refs=["ev-resolved"], observed_at="2026-12-09T14:00:00Z")
    assert resolved["status"] == "resolved"
    unresolved = verify_resolution({"status": "open"}, {"status": "open"}, evidence_refs=[], observed_at="2026-12-09T14:00:00Z")
    assert unresolved["status"] == "unresolved"


@pytest.mark.parametrize("override,code", [
    ({"account_id": ""}, "account_id_required"),
    ({"notices": {}}, "notices_must_be_list"),
    ({"notices": [{"classification": "healthy"}]}, "notice_classification_invalid"),
    ({"notices": [{"required_documents": "doc"}]}, "required_documents_invalid"),
])
def test_account_contract_rejects_invalid_shapes(override, code):
    with pytest.raises(AccountHealthError, match=code):
        assess_account_health(facts(**override))
