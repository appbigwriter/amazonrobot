"""Local validation against a verified Product Type Definition schema.

The schema is treated as read-only evidence.  This module validates supplied
values only; it does not choose category defaults or publish a listing.
"""

from __future__ import annotations

from collections.abc import Mapping
import math
from typing import Any


class CategoryValidationError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CategoryValidationError(code)
    return value.strip()


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and (not isinstance(value, float) or math.isfinite(value))
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, Mapping)
    return True


def _validate_value(value: Any, definition: Mapping[str, Any], path: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    expected = definition.get("type")
    expected_types = expected if isinstance(expected, list) else [expected] if expected else []
    if expected_types and not any(_type_matches(value, item) for item in expected_types if isinstance(item, str)):
        return [{"field": path, "status": "invalid", "reason": "type_mismatch", "expected": expected}]
    if "enum" in definition:
        enum = definition["enum"]
        if not isinstance(enum, list) or value not in enum:
            findings.append({"field": path, "status": "invalid", "reason": "enum_mismatch", "expected": enum})
    if isinstance(value, str):
        if isinstance(definition.get("minLength"), int) and len(value) < definition["minLength"]:
            findings.append({"field": path, "status": "invalid", "reason": "min_length", "expected": definition["minLength"]})
        if isinstance(definition.get("maxLength"), int) and len(value) > definition["maxLength"]:
            findings.append({"field": path, "status": "invalid", "reason": "max_length", "expected": definition["maxLength"]})
    if isinstance(value, list) and isinstance(definition.get("items"), Mapping):
        for index, item in enumerate(value):
            findings.extend(_validate_value(item, definition["items"], f"{path}[{index}]"))
    if isinstance(value, Mapping) and isinstance(definition.get("properties"), Mapping):
        nested_required = definition.get("required", [])
        if not isinstance(nested_required, list):
            raise CategoryValidationError("schema_required_invalid")
        for name in nested_required:
            if name not in value:
                findings.append({"field": f"{path}.{name}", "status": "pending", "reason": "required_missing"})
        for name, nested in definition["properties"].items():
            if name in value and isinstance(nested, Mapping):
                findings.extend(_validate_value(value[name], nested, f"{path}.{name}"))
    return findings


def validate_category_fields(*, fields: Mapping[str, Any], schema: Mapping[str, Any] | None,
                             schema_version: str | None, source_ref: str | None,
                             marketplace_id: str, product_type: str) -> dict[str, Any]:
    """Validate values and return deterministic per-field findings."""
    if not isinstance(fields, Mapping):
        raise CategoryValidationError("fields_required")
    marketplace_id = _text(marketplace_id, "marketplace_id_required")
    product_type = _text(product_type, "product_type_required")
    missing: list[str] = []
    if not isinstance(schema, Mapping):
        return {"status": "pending", "marketplace_id": marketplace_id, "product_type": product_type,
                "schema_version": schema_version, "source_ref": source_ref, "findings": [],
                "missing_data": ["category_schema"], "publication_ready": False,
                "external_mutation": "not_executed"}
    if not isinstance(schema_version, str) or not schema_version.strip():
        missing.append("schema_version")
    if not isinstance(source_ref, str) or not source_ref.strip():
        missing.append("schema_source")
    required = schema.get("required", [])
    properties = schema.get("properties", {})
    if not isinstance(required, list) or any(not isinstance(item, str) for item in required):
        raise CategoryValidationError("schema_required_invalid")
    if not isinstance(properties, Mapping):
        raise CategoryValidationError("schema_properties_invalid")
    findings: list[dict[str, Any]] = []
    for name in required:
        if name not in fields or fields[name] is None or fields[name] == "":
            findings.append({"field": name, "status": "pending", "reason": "required_missing"})
            missing.append(f"required:{name}")
    for name, value in fields.items():
        if not isinstance(name, str) or not name.strip():
            raise CategoryValidationError("field_name_invalid")
        definition = properties.get(name)
        if not isinstance(definition, Mapping):
            findings.append({"field": name, "status": "pending", "reason": "field_not_in_schema"})
            missing.append(f"unknown_field:{name}")
            continue
        value_findings = _validate_value(value, definition, name)
        if value_findings:
            findings.extend(value_findings)
            if any(item["status"] == "invalid" for item in value_findings):
                missing.append(f"invalid:{name}")
            elif any(item["status"] == "pending" for item in value_findings):
                missing.append(f"pending:{name}")
        else:
            findings.append({"field": name, "status": "valid", "reason": "schema_validated"})
    invalid = any(item["status"] == "invalid" for item in findings)
    pending = any(item["status"] == "pending" for item in findings) or bool(missing)
    return {"status": "invalid" if invalid else "pending" if pending else "ready",
            "marketplace_id": marketplace_id, "product_type": product_type,
            "schema_version": schema_version, "source_ref": source_ref,
            "required_fields": list(required), "findings": findings,
            "missing_data": list(dict.fromkeys(missing)), "publication_ready": not invalid and not pending,
            "external_mutation": "not_executed"}


__all__ = ["CategoryValidationError", "validate_category_fields"]
