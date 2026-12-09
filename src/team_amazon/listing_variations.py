"""Read-only validation of listing variation families (SPEC-15/28)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class VariationError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise VariationError(code)
    return value.strip()


def _refs(value: Any) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple, set)):
        raise VariationError("evidence_refs_invalid")
    return list(dict.fromkeys(item.strip() for item in value if isinstance(item, str) and item.strip()))


def validate_variation_family(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a supplied family without deciding to create/merge catalog items."""
    if not isinstance(facts, Mapping):
        raise VariationError("facts_required")
    parent_id = _text(facts.get("parent_id"), "parent_id_required")
    marketplace_id = _text(facts.get("marketplace_id"), "marketplace_id_required")
    theme = _text(facts.get("variation_theme"), "variation_theme_required")
    children = facts.get("children")
    if not isinstance(children, list) or not children:
        raise VariationError("variation_children_required")
    rules = facts.get("rules")
    missing: list[str] = []
    invalid: list[str] = []
    allowed_themes = None
    if not isinstance(rules, Mapping):
        missing.append("variation_rules")
    else:
        allowed_themes = rules.get("allowed_themes")
        if not isinstance(allowed_themes, list) or any(not isinstance(item, str) or not item.strip() for item in allowed_themes):
            raise VariationError("allowed_themes_invalid")
        if theme not in allowed_themes:
            invalid.append("variation_theme_not_allowed")
    seen_ids: set[str] = set()
    seen_skus: set[str] = set()
    seen_values: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for index, child in enumerate(children):
        if not isinstance(child, Mapping):
            raise VariationError("variation_child_invalid")
        child_id = _text(child.get("id", f"child-{index}"), "variation_child_id_required")
        sku = _text(child.get("sku"), "variation_child_sku_required")
        value = _text(child.get("value"), "variation_value_required")
        if child_id in seen_ids:
            invalid.append(f"duplicate_child:{child_id}")
        if sku in seen_skus:
            invalid.append(f"duplicate_sku:{sku}")
        if value in seen_values:
            invalid.append(f"duplicate_value:{value}")
        seen_ids.add(child_id)
        seen_skus.add(sku)
        seen_values.add(value)
        refs = _refs(child.get("evidence_refs"))
        if not refs:
            missing.append(f"evidence:{child_id}")
        normalized.append({"id": child_id, "sku": sku, "value": value, "evidence_refs": refs,
                           "marketplace_id": child.get("marketplace_id", marketplace_id)})
        if normalized[-1]["marketplace_id"] != marketplace_id:
            invalid.append(f"child_marketplace:{child_id}")
    if len(normalized) < 2:
        missing.append("variation_multiple_children")
    status = "invalid" if invalid else "pending" if missing else "ready"
    return {"status": status, "parent_id": parent_id, "marketplace_id": marketplace_id,
            "variation_theme": theme, "children": normalized,
            "rules_checked": allowed_themes is not None, "invalid_data": list(dict.fromkeys(invalid)),
            "missing_data": list(dict.fromkeys(missing)), "proposal": None,
            "external_mutation": "not_executed"}


__all__ = ["VariationError", "validate_variation_family"]
