import pytest

from team_amazon.programs_support import ProgramSupportError, assess_program, prepare_support_dossier, record_support_event


def program(**overrides):
    value = {
        "assessment_id": "assess-1", "account_id": "acct-1", "marketplace_id": "mkt-1", "program": "Custom",
        "need": "buyers need personalization", "availability": "available", "eligibility": "confirmed",
        "evidence_refs": ["ev-program"], "economics_ref": "econ-1", "requirements": ["capacity"],
    }
    value.update(overrides)
    return value


def test_suitable_program_is_a_reviewable_assessment_not_enrollment():
    result = assess_program(**program())
    assert result["recommendation"] == "suitable"
    assert result["enrollment_requested"] is False
    assert result["proposal_ref"] is None


def test_other_marketplace_or_unknown_cost_stays_conditional_or_inconclusive():
    other = assess_program(**program(local_marketplace_id="other"))
    assert other["recommendation"] == "unsuitable"
    pending = assess_program(**program(economics_ref=None, eligibility="pending"))
    assert pending["recommendation"] == "inconclusive"
    assert "economics_ref" in pending["missing_data"]


def test_support_dossier_is_redacted_and_not_sent_without_authorization():
    draft = prepare_support_dossier(case_id="case-1", account_id="acct-1", marketplace_id="mkt-1",
                                    recipient="seller-support", channel="portal", body="token=secret document issue",
                                    evidence_refs=["ev-1"], attachments=["doc-1"])
    assert draft["send_status"] == "not_requested"
    assert "secret" not in draft["body"]
    authorized = prepare_support_dossier(case_id="case-1", account_id="acct-1", marketplace_id="mkt-1",
                                         recipient="seller-support", channel="portal", body="Issue", evidence_refs=["ev-1"], authorization_ref="auth-1")
    assert authorized["send_status"] == "pending"


def test_support_response_does_not_equal_resolution_without_confirmation():
    draft = prepare_support_dossier(case_id="case-1", account_id="acct-1", marketplace_id="mkt-1",
                                    recipient="support", channel="portal", body="Issue", evidence_refs=["ev-1"], authorization_ref="auth-1")
    sent = record_support_event(draft, send_status="sent", observed_at="2026-12-09T10:00:00Z", external_reference="case-ext", response_status="received")
    assert sent["resolution_status"] == "verifying"
    resolved = record_support_event(sent, send_status="sent", observed_at="2026-12-09T11:00:00Z", external_reference="case-ext", response_status="resolved", resolution_confirmed=True)
    assert resolved["resolution_status"] == "resolved"


@pytest.mark.parametrize("kwargs,code", [
    ({"availability": "maybe"}, "availability_invalid"),
    ({"evidence_refs": []}, "evidence_refs"),
])
def test_program_contract_rejects_or_blocks_invalid_inputs(kwargs, code):
    if code == "evidence_refs":
        result = assess_program(**program(**kwargs))
        assert result["recommendation"] != "suitable"
        assert code in result["missing_data"]
    else:
        with pytest.raises(ProgramSupportError, match=code):
            assess_program(**program(**kwargs))


def test_support_event_sent_requires_external_reference():
    with pytest.raises(ProgramSupportError, match="external_reference_required"):
        record_support_event({"case_id": "case"}, send_status="sent", observed_at="2026-12-09T10:00:00Z")
