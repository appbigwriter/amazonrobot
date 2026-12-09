"""Read-only catalog/listing integrity checks (SPEC-28)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class CatalogQualityError(ValueError):
    """Stable local contract error; this module never mutates a catalog."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _required_text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CatalogQualityError(code)
    return value.strip()


def _refs(value: Any) -> list[str]:
    if value is None:
        return ()
    if not isinstance(value, (list, tuple, set)):
        return ()
    return list(dict.fromkeys(ref for ref in value if isinstance(ref, str) and ref.strip()))


def inspect_catalog(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Compare supplied snapshots and prepare an authorization-free proposal."""
    if not isinstance(facts, Mapping):
        raise CatalogQualityError("facts_must_be_object")
    context = facts.get("context")
    if not isinstance(context, Mapping):
        raise CatalogQualityError("catalog_context_required")
    operation_id = _required_text(context.get("operation_id"), "operation_id_required")
    account_id = _required_text(context.get("account_id"), "account_id_required")
    marketplace_id = _required_text(context.get("marketplace_id"), "marketplace_id_required")
    product_id = _required_text(facts.get("product_id"), "product_id_required")

    links_input = facts.get("links")
    missing: list[str] = []
    findings: list[dict[str, Any]] = []
    links: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    if links_input is None or links_input == []:
        missing.append("catalog_links")
    elif not isinstance(links_input, list):
        raise CatalogQualityError("links_must_be_list")
    else:
        for raw in links_input:
            if not isinstance(raw, Mapping):
                raise CatalogQualityError("link_must_be_object")
            link_account = raw.get("account_id", account_id)
            link_marketplace = raw.get("marketplace_id", marketplace_id)
            link_account = _required_text(link_account, "link_account_required")
            link_marketplace = _required_text(link_marketplace, "link_marketplace_required")
            if link_account != account_id or link_marketplace != marketplace_id:
                raise CatalogQualityError("link_context_mismatch")
            asin = raw.get("asin")
            sku = raw.get("sku")
            offer_id = raw.get("offer_id")
            if asin is not None:
                asin = _required_text(asin, "asin_invalid")
            if sku is not None:
                sku = _required_text(sku, "sku_invalid")
            if offer_id is not None:
                offer_id = _required_text(offer_id, "offer_id_invalid")
            if not any((asin, sku, offer_id)):
                raise CatalogQualityError("link_identity_missing")
            if sku is not None:
                key = (link_account, link_marketplace, sku)
                if key in seen:
                    findings.append({"field": "sku", "observed": sku, "expected": "unique within account/marketplace",
                                     "evidence_refs": _refs(raw.get("evidence_refs")), "editable": "no", "status": "ambiguous"})
                seen.add(key)
            links.append({"asin": asin, "sku": sku, "offer_id": offer_id,
                          "account_id": link_account, "marketplace_id": link_marketplace,
                          "state": raw.get("state", "observed")})

    observed = facts.get("observed")
    expected = facts.get("expected")
    if observed is None:
        observed = {}
        missing.append("catalog_snapshot")
    elif not isinstance(observed, Mapping):
        raise CatalogQualityError("observed_must_be_object")
    if expected is not None and not isinstance(expected, Mapping):
        raise CatalogQualityError("expected_must_be_object")
    expected = expected or {}
    evidence_by_field = facts.get("field_evidence") or {}
    if not isinstance(evidence_by_field, Mapping):
        raise CatalogQualityError("field_evidence_must_be_object")
    editable = facts.get("editable_fields") or {}
    if not isinstance(editable, Mapping):
        raise CatalogQualityError("editable_fields_must_be_object")

    for field, wanted in expected.items():
        if not isinstance(field, str) or not field.strip():
            raise CatalogQualityError("expected_field_invalid")
        refs = _refs(evidence_by_field.get(field))
        if field not in observed or observed.get(field) is None:
            findings.append({"field": field, "observed": None, "expected": wanted,
                             "evidence_refs": refs, "editable": editable.get(field, "unknown"),
                             "status": "missing"})
            missing.append(f"field:{field}")
        elif observed[field] != wanted:
            findings.append({"field": field, "observed": observed[field], "expected": wanted,
                             "evidence_refs": refs, "editable": editable.get(field, "unknown"),
                             "status": "mismatch"})
            if editable.get(field) == "yes" and not refs:
                missing.append(f"evidence:{field}")
            elif editable.get(field) not in {"yes", "no"}:
                missing.append(f"editability:{field}")

    requirements = facts.get("category_requirements")
    if facts.get("category_requirements_available") is False or requirements is None:
        missing.append("category_requirements")
    elif not isinstance(requirements, Mapping):
        raise CatalogQualityError("category_requirements_invalid")
    else:
        required_fields = requirements.get("required_fields", ())
        if not isinstance(required_fields, list) or any(not isinstance(field, str) or not field.strip() for field in required_fields):
            raise CatalogQualityError("required_fields_invalid")
        req_refs = _refs(requirements.get("evidence_refs"))
        for field in required_fields:
            if field not in observed or observed.get(field) is None:
                findings.append({"field": field, "observed": None, "expected": "required by supplied category schema",
                                 "evidence_refs": req_refs, "editable": editable.get(field, "unknown"), "status": "missing"})
                missing.append(f"required:{field}")

    stale_base = bool(facts.get("base_version") and facts.get("current_base_version") and
                      facts["base_version"] != facts["current_base_version"])
    if stale_base:
        missing.append("base_version_revalidation")
        findings.append({"field": "base_version", "observed": facts["current_base_version"],
                         "expected": facts["base_version"], "evidence_refs": (), "editable": "no", "status": "stale"})

    variation_requested = facts.get("variation_requested") is True
    if variation_requested and facts.get("variation_rules_confirmed") is not True:
        missing.append("variation_rules")
        findings.append({"field": "variation", "observed": facts.get("variation_group"),
                         "expected": "validated variation rule", "evidence_refs": _refs(facts.get("variation_evidence_refs")),
                         "editable": "unknown", "status": "needs_review"})

    explicit_path = facts.get("path")
    if explicit_path not in {None, "existing_offer", "new_catalog", "needs_review"}:
        raise CatalogQualityError("catalog_path_invalid")
    has_existing_offer = any(link.get("asin") and link.get("offer_id") for link in links)
    if has_existing_offer:
        path = "existing_offer"
    elif explicit_path is not None:
        path = explicit_path
    elif links:
        path = "needs_review"
    else:
        path = "needs_review"
    if variation_requested and facts.get("variation_rules_confirmed") is not True:
        path = "needs_review"

    changes = []
    for finding in findings:
        if finding["status"] == "mismatch" and finding["editable"] == "yes" and finding["evidence_refs"]:
            changes.append({"field": finding["field"], "from": finding["observed"], "to": finding["expected"],
                            "evidence_refs": finding["evidence_refs"]})
    proposal = None
    if changes and not stale_base and path != "needs_review":
        base_version = facts.get("base_version")
        if not isinstance(base_version, str) or not base_version.strip():
            missing.append("base_version")
        else:
            proposal = {"base_version": base_version, "changes": changes,
                        "verification": "re-read catalog snapshot and compare base_version"}
    unresolved = any(
        finding["status"] in {"ambiguous", "needs_review"} or
        (finding["status"] == "mismatch" and proposal is None)
        for finding in findings
    )
    status = "waiting_data" if missing else ("needs_review" if path == "needs_review" or unresolved else "ready")
    return {
        "status": status,
        "product_id": product_id,
        "context": {"operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id},
        "links": links,
        "findings": findings,
        "missing_data": list(dict.fromkeys(missing)),
        "path": path,
        "proposal": proposal,
        "authorization_required": bool(proposal),
    }


__all__ = ["CatalogQualityError", "inspect_catalog"]
