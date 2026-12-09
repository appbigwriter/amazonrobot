import pytest

from team_amazon.custom_flow import CustomFlowError, assess_custom_flow
from team_amazon.custom_readiness import build_custom_model


def model(**overrides):
    value = build_custom_model([
        {"id": "text", "kind": "text", "label": "Mensagem", "required": True,
         "constraints": {"max_length": 10}, "fabricable": True, "additional_cost": "2", "lead_time": "2d"},
        {"id": "color", "kind": "option", "label": "Cor", "required": True,
         "constraints": {"allowed_values": ["red", "blue"]}, "fabricable": True, "additional_cost": "0", "lead_time": "1d"},
    ], production_handoff="production-queue")
    value.update(overrides)
    return value


def test_valid_controlled_flow_is_ready_for_review_not_activation():
    result = assess_custom_flow(model=model(), captured={"text": "ok", "color": "red"},
                                production={"text": "ok", "color": "red"}, costs_validated=True,
                                logistics_validated=True, rule_version="custom-v1")
    assert result["status"] == "ready_for_review"
    assert result["production_spec"] == {"text": "ok", "color": "red"}
    assert result["activation_requested"] is False
    assert result["external_mutation"] == "not_executed"


def test_unknown_captured_option_is_not_dropped():
    result = assess_custom_flow(model=model(), captured={"text": "ok", "color": "red", "size": "L"},
                                production={"text": "ok", "color": "red"}, costs_validated=True,
                                logistics_validated=True, rule_version="custom-v1")
    assert result["status"] == "invalid"
    assert "unknown_selection:size" in result["missing_data"]


def test_missing_cost_logistics_or_rule_keeps_flow_pending():
    result = assess_custom_flow(model=model(), captured={"text": "ok", "color": "red"},
                                production={"text": "ok", "color": "red"}, costs_validated=False,
                                logistics_validated=False, rule_version=None)
    assert result["status"] == "pending"
    assert {"custom_costs", "custom_logistics", "custom_rule_version"}.issubset(result["missing_data"])


def test_lost_production_field_fails_even_when_dependencies_are_valid():
    result = assess_custom_flow(model=model(), captured={"text": "ok", "color": "red"},
                                production={"text": "ok"}, costs_validated=True,
                                logistics_validated=True, rule_version="custom-v1")
    assert result["status"] == "invalid"
    assert result["reason"] == "production_transmission_mismatch"
    assert result["transmission"]["lost_fields"] == ["color"]


def test_unfabricable_model_option_blocks_flow_before_production():
    broken = model(inputs=[{"id": "text", "kind": "text", "label": "Mensagem", "required": True,
                            "constraints": {}, "fabricable": "unknown", "additional_cost": None, "lead_time": None}])
    result = assess_custom_flow(model=broken, captured={"text": "ok"}, production={"text": "ok"},
                                costs_validated=True, logistics_validated=True, rule_version="custom-v1")
    assert result["status"] == "invalid"
    assert "fabricability:text" in result["missing_data"]
    assert "cost_or_lead_time:text" in result["missing_data"]


def test_invalid_selection_is_invalid_not_pending():
    result = assess_custom_flow(model=model(), captured={"text": "too-long-value", "color": "green"},
                                production={"text": "too-long-value", "color": "green"}, costs_validated=True,
                                logistics_validated=True, rule_version="custom-v1")
    assert result["status"] == "invalid"
    assert result["selection"]["errors"]


def test_flow_input_shape_is_sanitized():
    with pytest.raises(CustomFlowError, match="flow_inputs_required"):
        assess_custom_flow(model=model(), captured=[], production={}, costs_validated=True,
                           logistics_validated=True, rule_version="custom-v1")
