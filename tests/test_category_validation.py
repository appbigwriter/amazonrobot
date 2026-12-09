import math

import pytest

from team_amazon.category_validation import CategoryValidationError, validate_category_fields


SCHEMA = {
    "required": ["item_name", "brand", "count"],
    "properties": {
        "item_name": {"type": "string", "minLength": 2},
        "brand": {"type": "string", "enum": ["Acme", "Beta"]},
        "count": {"type": "integer"},
        "color": {"type": "string"},
        "dimensions": {"type": "object", "required": ["height"], "properties": {"height": {"type": "number"}}},
    },
}


def validate(fields, **overrides):
    value = {"fields": fields, "schema": SCHEMA, "schema_version": "v-1", "source_ref": "schema:shirt:v1",
             "marketplace_id": "mkt-1", "product_type": "SHIRT"}
    value.update(overrides)
    return validate_category_fields(**value)


def test_complete_category_fields_are_ready_with_schema_provenance():
    result = validate({"item_name": "Shirt", "brand": "Acme", "count": 2, "color": "blue"})
    assert result["status"] == "ready"
    assert result["publication_ready"] is True
    assert result["schema_version"] == "v-1" and result["source_ref"] == "schema:shirt:v1"


def test_missing_required_field_is_pending_not_defaulted():
    result = validate({"item_name": "Shirt", "brand": "Acme"})
    assert result["status"] == "pending"
    assert "required:count" in result["missing_data"]
    assert result["publication_ready"] is False


def test_type_enum_and_length_mismatches_are_invalid():
    result = validate({"item_name": "X", "brand": "Other", "count": "2"})
    assert result["status"] == "invalid"
    assert {item["reason"] for item in result["findings"]} >= {"min_length", "enum_mismatch", "type_mismatch"}


def test_nested_required_field_is_exposed_as_pending():
    result = validate({"item_name": "Shirt", "brand": "Acme", "count": 2, "dimensions": {}})
    assert result["status"] == "pending"
    assert any(item["field"] == "dimensions.height" for item in result["findings"])


def test_unknown_field_is_pending_instead_of_silently_discarded():
    result = validate({"item_name": "Shirt", "brand": "Acme", "count": 2, "made_up": "value"})
    assert result["status"] == "pending"
    assert "unknown_field:made_up" in result["missing_data"]


def test_missing_schema_is_explicit_and_never_ready():
    result = validate({"item_name": "Shirt"}, schema=None, schema_version=None, source_ref=None)
    assert result["status"] == "pending" and result["missing_data"] == ["category_schema"]


def test_schema_provenance_is_required_for_ready_status():
    result = validate({"item_name": "Shirt", "brand": "Acme", "count": 2}, schema_version=None, source_ref=None)
    assert result["status"] == "pending"
    assert set(result["missing_data"]) == {"schema_version", "schema_source"}


def test_invalid_schema_shapes_are_rejected_and_nonfinite_number_not_valid():
    with pytest.raises(CategoryValidationError, match="schema_required_invalid"):
        validate({"item_name": "Shirt"}, schema={"required": "item_name", "properties": {}})
    result = validate({"item_name": "Shirt", "brand": "Acme", "count": 2, "dimensions": {"height": math.nan}})
    assert result["status"] == "invalid"
