import pytest

from team_amazon.incident_operations import IncidentOperationsError, assess_restore_gate, triage_incident


EVENT = {"incident_id": "inc-1", "observed_at": "2026-12-09T12:00:00Z", "severity": "high",
         "source": "connector", "summary": "Connector token=secret failed", "evidence_refs": ["ev-1"],
         "next_action": "reconcile source"}
CONTEXT = {"account_id": "acct-1", "marketplace_id": "mkt-1"}


def test_incident_triage_routes_and_redacts_without_mutation():
    result = triage_incident(EVENT, context=CONTEXT, access_allowed=True)
    assert result["status"] == "triaged" and result["route"] == "integrations"
    assert result["escalation_required"] is True
    assert "secret" not in result["summary"]
    assert result["external_mutation"] == "not_executed"


def test_missing_evidence_or_source_stays_pending():
    result = triage_incident({**EVENT, "source": "unknown", "evidence_refs": []}, context=CONTEXT, access_allowed=True)
    assert result["status"] == "pending"
    assert {"evidence_refs", "incident_source"}.issubset(result["missing_data"])


def test_denied_incident_does_not_reflect_details():
    result = triage_incident(EVENT, context=CONTEXT, access_allowed=False)
    assert result == {"status": "access_denied", "incident_id": None, "details": None, "external_mutation": "not_executed"}


def test_restore_gate_blocks_unvalidated_or_unknown_state():
    result = assess_restore_gate(backup={"status": "validated"}, restore={"status": "consistent", "audit_preserved": True}, external_state_known=True)
    assert result["status"] == "eligible_for_release_review"
    assert result["external_actions_replayed"] is False
    blocked = assess_restore_gate(backup={"status": "missing"}, restore={"status": "failed"}, external_state_known=False)
    assert blocked["status"] == "blocked"
    assert set(blocked["blockers"]) == {"backup_not_validated", "restore_not_consistent", "external_state_unknown"}


@pytest.mark.parametrize("event,code", [
    ({**EVENT, "incident_id": ""}, "incident_id_required"),
    ({**EVENT, "severity": "urgent"}, "severity_invalid"),
    ({**EVENT, "observed_at": "later"}, "observed_at_invalid"),
])
def test_incident_shapes_are_stable(event, code):
    with pytest.raises(IncidentOperationsError, match=code):
        triage_incident(event, context=CONTEXT, access_allowed=True)
