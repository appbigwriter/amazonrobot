import pytest

from team_amazon.custom_readiness import (
    CustomReadinessError,
    assess_custom,
    build_custom_model,
    validate_custom_selection,
    verify_custom_flow,
)


def assessment(**overrides):
    value = {
        "product_id": "p-1", "account_id": "acct-1", "marketplace_id": "mkt-1",
        "personalization_need": True, "regional_availability": "available", "product_suitability": "suitable",
        "eligibility": {"status": "confirmed", "checked_at": "2026-12-09T10:00:00Z", "valid_until": "2026-12-10T10:00:00Z", "evidence_refs": ["ev-elig"], "rule_refs": ["rule-local"]},
    }
    value.update(overrides)
    return value


def model():
    return build_custom_model([
        {"id": "text", "kind": "text", "label": "Mensagem", "required": True,
         "constraints": {"max_length": 10}, "fabricable": True, "additional_cost": "2", "lead_time": "2d"},
        {"id": "color", "kind": "option", "label": "Cor", "required": True,
         "constraints": {"allowed_values": ["red", "blue"]}, "fabricable": True, "additional_cost": "0", "lead_time": "1d"},
    ], production_handoff="production-queue")


def test_confirmed_local_custom_conditions_are_reviewable_not_enrolled():
    result = assess_custom(assessment())
    assert result["status"] == "eligible_for_review"
    assert result["regional_availability"] == "available"
    assert result["eligibility"]["evidence_refs"] == ["ev-elig"]
    assert result["enrollment_requested"] is False
    assert result["external_mutation"] == "not_executed"


def test_other_region_or_unknown_account_eligibility_stays_conditional():
    other = assess_custom(assessment(regional_availability="unknown", eligibility={"status": "unknown"}))
    assert other["status"] == "pending"
    assert other["reason"] == "local_conditions_not_confirmed"
    unavailable = assess_custom(assessment(regional_availability="unavailable"))
    assert unavailable["status"] == "not_recommended"
    assert unavailable["reason"] == "regional_program_unavailable"
    not_eligible = assess_custom(assessment(eligibility={"status": "not_eligible", "evidence_refs": ["ev-no"]}))
    assert not_eligible["reason"] == "account_not_eligible"


def test_model_requires_fabricability_cost_and_lead_time():
    result = build_custom_model([{"id": "file", "kind": "image", "label": "Arquivo", "required": True,
                                  "constraints": {}, "fabricable": "unknown"}])
    assert result["status"] == "pending"
    assert "fabricability:file" in result["missing_data"]
    assert "cost_or_lead_time:file" in result["missing_data"]


def test_selection_rejects_missing_nonfabricable_and_constraint_violations():
    package = model()
    assert validate_custom_selection(package, {"text": "ok", "color": "red"})["status"] == "valid"
    missing = validate_custom_selection(package, {"text": "ok"})
    assert "missing:color" in missing["errors"]
    invalid = validate_custom_selection(package, {"text": "too-long-value", "color": "green"})
    assert invalid["status"] == "invalid"
    assert "max_length:text" in invalid["errors"]


def test_flow_requires_exact_transmission_to_production():
    package = model()
    passed = verify_custom_flow({"text": "ok", "color": "red"}, {"text": "ok", "color": "red"}, model=package)
    assert passed["status"] == "passed"
    failed = verify_custom_flow({"text": "ok", "color": "red"}, {"text": "ok"}, model=package)
    assert failed["status"] == "failed"
    assert failed["lost_fields"] == ["color"]


@pytest.mark.parametrize("override,code", [
    ({"personalization_need": "yes"}, "personalization_need_required"),
    ({"eligibility": {"status": "confirmed", "checked_at": "x", "valid_until": "y"}}, "eligibility_evidence"),
    ({"regional_availability": "maybe"}, "regional_availability_invalid"),
])
def test_custom_contract_rejects_ambiguous_inputs(override, code):
    if override.get("eligibility", {}).get("status") == "confirmed":
        result = assess_custom(assessment(**override))
        assert result["status"] == "pending"
        assert code in result["missing_data"]
    else:
        with pytest.raises(CustomReadinessError, match=code):
            assess_custom(assessment(**override))
