import pytest

from team_amazon.listing_variations import VariationError, validate_variation_family


def family(**overrides):
    value = {
        "parent_id": "parent-1", "marketplace_id": "mkt-1", "variation_theme": "COLOR",
        "rules": {"allowed_themes": ["COLOR", "SIZE"]},
        "children": [
            {"id": "child-red", "sku": "SKU-RED", "value": "Red", "evidence_refs": ["ev-red"]},
            {"id": "child-blue", "sku": "SKU-BLUE", "value": "Blue", "evidence_refs": ["ev-blue"]},
        ],
    }
    value.update(overrides)
    return value


def test_valid_family_is_ready_but_not_auto_grouped_or_mutated():
    result = validate_variation_family(family())
    assert result["status"] == "ready"
    assert [child["sku"] for child in result["children"]] == ["SKU-RED", "SKU-BLUE"]
    assert result["proposal"] is None and result["external_mutation"] == "not_executed"


def test_missing_rules_or_child_evidence_stays_pending():
    no_rules = validate_variation_family(family(rules=None))
    assert no_rules["status"] == "pending" and "variation_rules" in no_rules["missing_data"]
    no_evidence = validate_variation_family(family(children=[{**family()["children"][0], "evidence_refs": []}, family()["children"][1]]))
    assert no_evidence["status"] == "pending" and "evidence:child-red" in no_evidence["missing_data"]


def test_duplicate_sku_or_value_is_invalid_not_merged():
    children = [family()["children"][0], {**family()["children"][1], "sku": "SKU-RED"}]
    result = validate_variation_family(family(children=children))
    assert result["status"] == "invalid" and "duplicate_sku:SKU-RED" in result["invalid_data"]
    values = [family()["children"][0], {**family()["children"][1], "value": "Red"}]
    result = validate_variation_family(family(children=values))
    assert "duplicate_value:Red" in result["invalid_data"]


def test_other_marketplace_child_is_invalid():
    result = validate_variation_family(family(children=[{**family()["children"][0], "marketplace_id": "US"}, family()["children"][1]]))
    assert result["status"] == "invalid" and "child_marketplace:child-red" in result["invalid_data"]


def test_unallowed_theme_is_invalid_and_does_not_infer_rule():
    result = validate_variation_family(family(variation_theme="MATERIAL"))
    assert result["status"] == "invalid" and "variation_theme_not_allowed" in result["invalid_data"]


def test_single_child_is_pending_not_a_family():
    result = validate_variation_family(family(children=[family()["children"][0]]))
    assert result["status"] == "pending" and "variation_multiple_children" in result["missing_data"]


@pytest.mark.parametrize("override,code", [
    ({"parent_id": ""}, "parent_id_required"),
    ({"children": []}, "variation_children_required"),
    ({"rules": {"allowed_themes": "COLOR"}}, "allowed_themes_invalid"),
])
def test_variation_shape_errors_are_stable(override, code):
    with pytest.raises(VariationError, match=code):
        validate_variation_family(family(**override))
