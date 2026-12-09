import pytest

from team_amazon.pilot_gate import PilotGateError, qualify_pilot


def _kwargs(**overrides):
    value = {"isolation_verified": True, "access_denial_verified": True,
             "secret_redaction_verified": True, "audit_verified": True,
             "restore_verified": True, "external_actions_unknown": False,
             "evidence_refs": ["ev-1"], "available_evidence_refs": {"ev-1"},
             "actor_id": "operator-1"}
    value.update(overrides)
    return value


def test_pilot_is_eligible_only_with_all_checks_and_scoped_evidence():
    result = qualify_pilot(**_kwargs())
    assert result["status"] == "eligible"
    assert result["release_decision"] == "pilot_allowed"
    assert result["external_mutation"] is False


def test_unknown_external_actions_or_missing_evidence_blocks():
    result = qualify_pilot(**_kwargs(external_actions_unknown=True, evidence_refs=["missing"]))
    assert result["status"] == "blocked"
    assert {"external_actions_unknown", "evidence_scope_denied"}.issubset(result["blockers"])


@pytest.mark.parametrize("overrides,code", [
    ({"actor_id": ""}, "actor_required"),
    ({"isolation_verified": "yes"}, "pilot_check_invalid"),
])
def test_pilot_input_contract_is_stable(overrides, code):
    with pytest.raises(PilotGateError, match=code):
        qualify_pilot(**_kwargs(**overrides))


def test_empty_evidence_blocks_without_claiming_eligibility():
    result = qualify_pilot(**_kwargs(evidence_refs=[]))
    assert result["status"] == "blocked" and "evidence_refs_required" in result["blockers"]
