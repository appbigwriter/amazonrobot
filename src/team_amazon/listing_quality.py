"""Review-only listing content and category readiness checks (SPEC-30/15)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class ListingQualityError(ValueError):
    """Stable contract error; this module never publishes a listing."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


VALIDATIONS = {"valid", "pending", "invalid"}
ASSET_TYPES = {"image", "video", "aplus"}
ASSET_STAGES = {"brief", "produced", "validated"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ListingQualityError(code)
    return value.strip()


def _refs(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise ListingQualityError("evidence_refs_invalid")
    return list(dict.fromkeys(ref for ref in value if isinstance(ref, str) and ref.strip()))


def _field_value(field: Mapping[str, Any]) -> Any:
    return field.get("value")


def validate_listing_package(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a supplied content package and return a non-publishing review."""
    if not isinstance(facts, Mapping):
        raise ListingQualityError("facts_must_be_object")
    product_id = _text(facts.get("product_id"), "product_id_required")
    marketplace_id = _text(facts.get("marketplace_id"), "marketplace_id_required")
    base_version = _text(facts.get("base_version"), "base_version_required")
    raw_fields = facts.get("fields", [])
    if not isinstance(raw_fields, list):
        raise ListingQualityError("fields_must_be_list")
    fields: list[dict[str, Any]] = []
    missing: list[str] = []
    if not raw_fields:
        missing.append("listing_fields")
    for raw in raw_fields:
        if not isinstance(raw, Mapping):
            raise ListingQualityError("field_must_be_object")
        name = _text(raw.get("name"), "field_name_required")
        refs = _refs(raw.get("claim_refs"))
        requested_validation = raw.get("validation", "pending")
        if requested_validation not in VALIDATIONS:
            raise ListingQualityError("field_validation_invalid")
        value = _field_value(raw)
        validation = requested_validation
        if value is None or value == "":
            validation = "pending"
            missing.append(f"field:{name}")
        if not refs and raw.get("claim_required") is True:
            validation = "pending"
            missing.append(f"evidence:{name}")
        if raw.get("conflict") is True:
            validation = "pending"
            missing.append(f"conflict:{name}")
        fields.append({"name": name, "value": value, "claim_refs": refs, "validation": validation})

    claims = facts.get("claims", [])
    if not isinstance(claims, list):
        raise ListingQualityError("claims_must_be_list")
    claim_findings: list[dict[str, Any]] = []
    for raw in claims:
        if not isinstance(raw, Mapping):
            raise ListingQualityError("claim_must_be_object")
        field = _text(raw.get("field"), "claim_field_required")
        text = _text(raw.get("text"), "claim_text_required")
        refs = _refs(raw.get("evidence_refs"))
        status = "valid"
        if raw.get("conflict") is True:
            status = "pending"
            missing.append(f"conflict:{field}")
        elif not refs:
            status = "pending"
            missing.append(f"evidence:{field}")
        claim_findings.append({"field": field, "text": text, "evidence_refs": refs, "validation": status})

    rules_available = facts.get("rules_available")
    if rules_available is not True:
        missing.append("marketplace_rules")
    rules = facts.get("rules")
    if rules is not None and not isinstance(rules, Mapping):
        raise ListingQualityError("rules_invalid")

    raw_assets = facts.get("assets", [])
    if not isinstance(raw_assets, list):
        raise ListingQualityError("assets_must_be_list")
    assets: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_assets):
        if not isinstance(raw, Mapping):
            raise ListingQualityError("asset_must_be_object")
        asset_id = str(raw.get("id", index))
        asset_type = _text(raw.get("type"), "asset_type_required")
        stage = _text(raw.get("stage"), "asset_stage_required")
        if asset_type not in ASSET_TYPES:
            raise ListingQualityError("asset_type_invalid")
        if stage not in ASSET_STAGES:
            raise ListingQualityError("asset_stage_invalid")
        authorized = raw.get("authorized", "unknown")
        if authorized not in {True, False, "unknown"}:
            raise ListingQualityError("asset_authorization_invalid")
        requirements = raw.get("requirements", [])
        if not isinstance(requirements, list) or any(not isinstance(item, str) for item in requirements):
            raise ListingQualityError("asset_requirements_invalid")
        if authorized is not True:
            missing.append(f"asset_authorization:{asset_id}")
        if stage != "validated":
            missing.append(f"asset_validation:{asset_id}")
        assets.append({"id": asset_id, "type": asset_type, "stage": stage,
                       "authorized": authorized, "requirements": requirements})

    if facts.get("aplus_requested") is True and facts.get("aplus_eligible") is not True:
        missing.append("aplus_eligibility")

    previous_fields = facts.get("previous_fields")
    if previous_fields is not None and not isinstance(previous_fields, Mapping):
        raise ListingQualityError("previous_fields_invalid")
    diff: list[dict[str, Any]] = []
    if isinstance(previous_fields, Mapping):
        current_by_name = {field["name"]: field.get("value") for field in fields}
        for name in sorted(set(previous_fields) | set(current_by_name)):
            old = previous_fields.get(name)
            new = current_by_name.get(name)
            if old != new:
                diff.append({"field": name, "from": old, "to": new})
    approved_version = facts.get("approved_version")
    if approved_version is not None and (not isinstance(approved_version, str) or not approved_version.strip()):
        raise ListingQualityError("approved_version_invalid")
    if approved_version is not None and approved_version != base_version:
        missing.append("approval_revalidation")

    publication_ready = not missing and all(field["validation"] == "valid" for field in fields) and all(
        claim["validation"] == "valid" for claim in claim_findings
    )
    if approved_version is None and diff:
        publication_ready = False
        missing.append("human_approval")
    missing = list(dict.fromkeys(missing))
    status = "ready_for_review" if publication_ready else "waiting_data"
    return {
        "status": status,
        "product_id": product_id,
        "marketplace_id": marketplace_id,
        "base_version": base_version,
        "fields": fields,
        "claims": claim_findings,
        "assets": assets,
        "diff": diff,
        "missing_data": missing,
        "publication_ready": publication_ready,
        "authorization_required": True,
        "external_publication": "not_executed",
    }


__all__ = ["ListingQualityError", "validate_listing_package"]
