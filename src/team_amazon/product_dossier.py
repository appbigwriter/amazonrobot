"""Context-scoped product dossier projections (SPEC-14 / US-14-04).

The dossier is deliberately a read-only projection over facts supplied by the
caller.  It does not query Amazon, infer an offer from an ASIN, or turn an
unavailable module into a healthy/empty one.  A persistence adapter can store
the returned projection and use :func:`append_history` with optimistic
versioning; this module itself has no side effects.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any


class ProductDossierError(ValueError):
    """Stable local errors suitable for a service boundary."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_CONTEXT_KEYS = ("operation_id", "account_id", "marketplace_id")
_MODULES = ("listing", "discovery", "custom", "logistics", "economics", "ads", "cases", "history")
_MODULE_STATES = {"available", "enabled", "disabled", "waiting_data", "unavailable"}
_FACT_STATES = {"declared", "observed", "inferred", "confirmed", "disputed", "expired", "suggested"}


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProductDossierError(code)
    return value.strip()


def _context(value: Any, code: str = "context_required") -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise ProductDossierError(code)
    result: dict[str, str] = {}
    for key in _CONTEXT_KEYS:
        result[key] = _text(value.get(key), f"{key}_required")
    return result


def _unique(values: Sequence[Any], code: str) -> list[str]:
    if not isinstance(values, (list, tuple)):
        raise ProductDossierError(code)
    result: list[str] = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ProductDossierError(code)
        value = value.strip()
        if value not in result:
            result.append(value)
    return result


def _module(name: str, raw: Any) -> dict[str, Any]:
    """Normalize one module while preserving an honest unavailable state."""
    if raw is None:
        return {"name": name, "state": "unavailable", "explanation": "module_not_loaded",
                "metrics": None, "missing_data": [f"module:{name}"]}
    if not isinstance(raw, Mapping):
        raise ProductDossierError("module_must_be_object")
    state = raw.get("state", raw.get("status", "unavailable"))
    if state not in _MODULE_STATES:
        raise ProductDossierError("module_state_invalid")
    missing = raw.get("missing_data", [])
    if missing is None:
        missing = []
    missing = _unique(missing, "module_missing_data_invalid")
    explanation = raw.get("explanation")
    if explanation is not None:
        explanation = _text(explanation, "module_explanation_invalid")
    if state in {"disabled", "waiting_data", "unavailable"} and not explanation:
        explanation = "module_not_available_in_current_context"
    # A caller may provide metrics only for an explicitly available module.
    # For Ads this is especially important: an inactive integration must not
    # be rendered as zero exposure or zero sales.
    metrics = deepcopy(raw.get("metrics")) if state in {"available", "enabled"} else None
    if state in {"disabled", "waiting_data", "unavailable"} and name not in missing:
        missing.insert(0, f"module:{name}")
    return {"name": name, "state": state, "explanation": explanation, "metrics": metrics,
            "missing_data": list(dict.fromkeys(missing))}


def _offers(product: Mapping[str, Any], context: Mapping[str, str]) -> tuple[list[dict[str, Any]], list[str]]:
    raw = product.get("offers", product.get("links", []))
    if raw is None:
        raw = []
    if not isinstance(raw, list):
        raise ProductDossierError("offers_must_be_list")
    offers: list[dict[str, Any]] = []
    missing: list[str] = []
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            raise ProductDossierError("offer_must_be_object")
        offer = {"offer_id": item.get("offer_id"), "asin": item.get("asin"), "sku": item.get("sku"),
                 "account_id": item.get("account_id", context["account_id"]),
                 "marketplace_id": item.get("marketplace_id", context["marketplace_id"]),
                 "state": item.get("state", "observed")}
        for field in ("offer_id", "asin", "sku"):
            if not isinstance(offer[field], str) or not offer[field].strip():
                missing.append(f"offer:{index}:{field}")
            elif field != "offer_id":
                offer[field] = offer[field].strip()
        if offer["account_id"] != context["account_id"] or offer["marketplace_id"] != context["marketplace_id"]:
            offer["state"] = "context_mismatch"
            missing.append(f"offer:{index}:context")
        offers.append(offer)
    return offers, missing


def _plan(raw: Any) -> tuple[dict[str, Any], list[str]]:
    if raw is None:
        return {"state": "unavailable", "owner": None, "next_action": None, "status": None,
                "missing_data": ["plan"]}, ["plan"]
    if not isinstance(raw, Mapping):
        raise ProductDossierError("plan_must_be_object")
    owner = raw.get("owner", raw.get("assignee"))
    next_action = raw.get("next_action")
    status = raw.get("status")
    missing: list[str] = []
    if not isinstance(owner, str) or not owner.strip():
        missing.append("plan:owner")
        owner = None
    else:
        owner = owner.strip()
    if not isinstance(next_action, str) or not next_action.strip():
        missing.append("plan:next_action")
        next_action = None
    else:
        next_action = next_action.strip()
    if status is not None and (not isinstance(status, str) or not status.strip()):
        raise ProductDossierError("plan_status_invalid")
    return {"state": "available" if not missing else "waiting_data", "owner": owner,
            "next_action": next_action, "status": status.strip() if isinstance(status, str) else None,
            "missing_data": list(missing)}, missing


def _history(raw: Any) -> tuple[list[dict[str, Any]], str, list[str]]:
    if raw is None:
        return [], "unavailable", ["history"]
    if not isinstance(raw, list):
        raise ProductDossierError("history_must_be_list")
    events: list[dict[str, Any]] = []
    missing: list[str] = []
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            raise ProductDossierError("history_event_must_be_object")
        event_id = item.get("event_id", item.get("id"))
        kind = item.get("kind", item.get("type"))
        if not isinstance(event_id, str) or not event_id.strip():
            missing.append(f"history:{index}:event_id")
        if not isinstance(kind, str) or not kind.strip():
            missing.append(f"history:{index}:kind")
        event = {"event_id": event_id.strip() if isinstance(event_id, str) else None,
                 "kind": kind.strip() if isinstance(kind, str) else None,
                 "occurred_at": item.get("occurred_at"), "actor": item.get("actor"),
                 "status": item.get("status"), "evidence_refs": deepcopy(item.get("evidence_refs", []))}
        if not isinstance(event["evidence_refs"], list):
            raise ProductDossierError("history_evidence_refs_invalid")
        events.append(event)
    return events, "available" if not missing else "waiting_data", missing


def _cases(raw: Any, context: Mapping[str, str]) -> tuple[list[dict[str, Any]], list[str]]:
    if raw is None:
        return [], ["cases"]
    if not isinstance(raw, list):
        raise ProductDossierError("cases_must_be_list")
    result: list[dict[str, Any]] = []
    missing: list[str] = []
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            raise ProductDossierError("case_must_be_object")
        case_id = item.get("case_id", item.get("id"))
        if not isinstance(case_id, str) or not case_id.strip():
            missing.append(f"case:{index}:case_id")
        case_context = item.get("context")
        if case_context is not None:
            if not isinstance(case_context, Mapping) or any(case_context.get(key) != context[key] for key in _CONTEXT_KEYS):
                missing.append(f"case:{index}:context")
        owner = item.get("owner", item.get("assignee"))
        next_action = item.get("next_action")
        status = item.get("status")
        if not isinstance(owner, str) or not owner.strip():
            missing.append(f"case:{index}:owner")
            owner = None
        if not isinstance(next_action, str) or not next_action.strip():
            missing.append(f"case:{index}:next_action")
            next_action = None
        if not isinstance(status, str) or not status.strip():
            missing.append(f"case:{index}:status")
            status = None
        refs = item.get("evidence_refs", [])
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ProductDossierError("case_evidence_refs_invalid")
        result.append({"case_id": case_id.strip() if isinstance(case_id, str) else None,
                       "owner": owner.strip() if isinstance(owner, str) else None,
                       "next_action": next_action.strip() if isinstance(next_action, str) else None,
                       "status": status.strip() if isinstance(status, str) else None,
                       "evidence_refs": list(dict.fromkeys(ref.strip() for ref in refs))})
    return result, missing


def _facts(raw: Any) -> tuple[list[dict[str, Any]], list[str], list[dict[str, Any]]]:
    if raw is None:
        return [], ["facts"], []
    if not isinstance(raw, list):
        raise ProductDossierError("facts_must_be_list")
    result: list[dict[str, Any]] = []
    missing: list[str] = []
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            raise ProductDossierError("fact_must_be_object")
        attribute = item.get("attribute", item.get("name"))
        if not isinstance(attribute, str) or not attribute.strip():
            missing.append(f"fact:{index}:attribute")
            attribute = None
        status = item.get("status", "declared")
        if status not in _FACT_STATES:
            raise ProductDossierError("fact_status_invalid")
        refs = item.get("evidence_refs", [])
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ProductDossierError("fact_evidence_refs_invalid")
        normalized_refs = list(dict.fromkeys(ref.strip() for ref in refs))
        if status in {"observed", "confirmed", "disputed"} and not normalized_refs:
            missing.append(f"fact:{index}:evidence")
        if item.get("value") is None and status != "suggested":
            missing.append(f"fact:{index}:value")
        result.append({"attribute": attribute.strip() if isinstance(attribute, str) else None,
                       "value": deepcopy(item.get("value")), "unit": item.get("unit"),
                       "origin": item.get("origin", item.get("source_ref")), "status": status,
                       "evidence_refs": normalized_refs})
    conflicts: list[dict[str, Any]] = []
    by_attribute: dict[str, list[dict[str, Any]]] = {}
    for index, fact in enumerate(result):
        if fact["attribute"] is not None:
            by_attribute.setdefault(fact["attribute"], []).append({"index": index, **fact})
    for attribute, candidates in by_attribute.items():
        values: list[Any] = []
        for candidate in candidates:
            if not any(candidate["value"] == value for value in values):
                values.append(deepcopy(candidate["value"]))
        if len(values) > 1 or any(candidate["status"] == "disputed" for candidate in candidates):
            conflict = {"attribute": attribute, "fact_indexes": [candidate["index"] for candidate in candidates],
                        "values": values, "evidence_refs": list(dict.fromkeys(
                            ref for candidate in candidates for ref in candidate["evidence_refs"])),
                        "status": "unresolved"}
            conflicts.append(conflict)
            missing.append(f"fact_conflict:{attribute}")
    return result, list(dict.fromkeys(missing)), conflicts


def build_product_dossier(product: Mapping[str, Any], *, context: Mapping[str, Any],
                          plan: Mapping[str, Any] | None = None, history: list[Mapping[str, Any]] | None = None,
                          modules: Mapping[str, Any] | None = None, cases: list[Mapping[str, Any]] | None = None,
                          access_allowed: bool = True) -> dict[str, Any]:
    """Build an honest product projection scoped to one operation/account/marketplace."""
    if not isinstance(product, Mapping):
        raise ProductDossierError("product_required")
    if access_allowed is not True:
        raise ProductDossierError("access_denied")
    requested = _context(context, "context_required")
    product_context = product.get("context", requested)
    actual = _context(product_context, "product_context_required")
    if actual != requested:
        raise ProductDossierError("context_mismatch")
    product_id = _text(product.get("product_id", product.get("id")), "product_id_required")
    offers, offer_missing = _offers(product, requested)
    plan_view, plan_missing = _plan(plan)
    history_view, history_state, history_missing = _history(history)
    cases_view, cases_missing = _cases(cases, requested)
    facts_view, facts_missing, fact_conflicts = _facts(product.get("facts"))
    supplied_modules = modules or {}
    if not isinstance(supplied_modules, Mapping):
        raise ProductDossierError("modules_must_be_object")
    module_views = {name: _module(name, supplied_modules.get(name)) for name in _MODULES}
    missing = list(dict.fromkeys([*offer_missing, *plan_missing, *history_missing, *cases_missing, *facts_missing,
                                  *(ref for module in module_views.values() for ref in module["missing_data"])]))
    identifiers = {"product_id": product_id, "name": product.get("name"), "brand": product.get("brand"),
                   "asin": product.get("asin"), "sku": product.get("sku")}
    return {"status": "waiting_data" if missing else "observed", "version": 1, "product_id": product_id,
            "context": requested, "identifiers": identifiers, "offers": offers, "facts": facts_view,
            "fact_conflicts": fact_conflicts,
            "plan": plan_view, "history": {"state": history_state, "version": 1,
                                             "events": history_view, "missing_data": history_missing},
            "cases": cases_view,
            "modules": module_views, "missing_data": missing, "authorization_required": True,
            "external_mutation": "not_executed"}


def append_history(dossier: Mapping[str, Any], event: Mapping[str, Any], *, expected_version: int) -> dict[str, Any]:
    """Return a new dossier revision, refusing stale writes and malformed events."""
    if not isinstance(dossier, Mapping) or not isinstance(event, Mapping):
        raise ProductDossierError("history_inputs_required")
    _context(dossier.get("context"))
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise ProductDossierError("history_version_invalid")
    if dossier.get("version", expected_version) != expected_version:
        raise ProductDossierError("dossier_version_conflict")
    history = dossier.get("history")
    if not isinstance(history, Mapping) or history.get("version") != expected_version:
        raise ProductDossierError("history_version_conflict")
    events = history.get("events")
    if not isinstance(events, list):
        raise ProductDossierError("history_events_invalid")
    event_id = _text(event.get("event_id", event.get("id")), "history_event_id_required")
    kind = _text(event.get("kind", event.get("type")), "history_kind_required")
    if any(item.get("event_id") == event_id for item in events if isinstance(item, Mapping)):
        raise ProductDossierError("history_event_duplicate")
    result = deepcopy(dict(dossier))
    new_event = {"event_id": event_id, "kind": kind, "occurred_at": event.get("occurred_at"),
                 "actor": event.get("actor"), "status": event.get("status"),
                 "evidence_refs": deepcopy(event.get("evidence_refs", []))}
    if (not isinstance(new_event["evidence_refs"], list)
            or any(not isinstance(ref, str) or not ref.strip() for ref in new_event["evidence_refs"])):
        raise ProductDossierError("history_evidence_refs_invalid")
    new_event["evidence_refs"] = list(dict.fromkeys(ref.strip() for ref in new_event["evidence_refs"]))
    result["history"] = {"state": "available", "version": expected_version + 1,
                          "events": [*deepcopy(events), new_event], "missing_data": []}
    result["version"] = int(dossier.get("version", 1)) + 1
    result["missing_data"] = [ref for ref in result.get("missing_data", []) if ref != "history"]
    if result.get("status") == "waiting_data" and not result["missing_data"]:
        result["status"] = "observed"
    return result


def paginate_dossier_history(dossier: Mapping[str, Any], *, cursor: int = 0, limit: int = 25) -> dict[str, Any]:
    """Project bounded history pages without implying missing events are empty success."""
    if not isinstance(dossier, Mapping):
        raise ProductDossierError("dossier_required")
    _context(dossier.get("context"))
    if isinstance(cursor, bool) or not isinstance(cursor, int) or cursor < 0:
        raise ProductDossierError("history_cursor_invalid")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ProductDossierError("history_limit_invalid")
    history = dossier.get("history")
    if not isinstance(history, Mapping):
        raise ProductDossierError("history_invalid")
    events = history.get("events", [])
    if not isinstance(events, list) or any(not isinstance(item, Mapping) for item in events):
        raise ProductDossierError("history_events_invalid")
    total = len(events)
    items = []
    for index, event in enumerate(events[cursor:cursor + limit], start=cursor + 1):
        item = deepcopy(dict(event))
        item["sequence"] = index
        items.append(item)
    return {"product_id": dossier.get("product_id"), "context": _context(dossier.get("context")),
            "items": items, "cursor": cursor, "next_cursor": cursor + limit if cursor + limit < total else None,
            "total": total, "version": dossier.get("version", history.get("version", 1)),
            "coverage": "local_history", "missing_data": [] if total else ["history_events"],
            "external_mutation": "not_executed"}


def resolve_product_fact_conflict(dossier: Mapping[str, Any], *, attribute: str,
                                  selected_fact_index: int, rationale: str,
                                  evidence_refs: list[str], expected_version: int) -> dict[str, Any]:
    """Record a supported choice while preserving every original fact value."""
    if not isinstance(dossier, Mapping):
        raise ProductDossierError("dossier_required")
    _context(dossier.get("context"))
    attribute = _text(attribute, "attribute_required")
    rationale = _text(rationale, "conflict_rationale_required")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise ProductDossierError("dossier_version_invalid")
    if dossier.get("version", 1) != expected_version:
        raise ProductDossierError("dossier_version_conflict")
    if isinstance(selected_fact_index, bool) or not isinstance(selected_fact_index, int) or selected_fact_index < 0:
        raise ProductDossierError("selected_fact_index_invalid")
    if not isinstance(evidence_refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
        raise ProductDossierError("conflict_evidence_refs_invalid")
    refs = list(dict.fromkeys(ref.strip() for ref in evidence_refs))
    if not refs:
        raise ProductDossierError("conflict_evidence_required")
    conflicts = deepcopy(dossier.get("fact_conflicts", []))
    if not isinstance(conflicts, list):
        raise ProductDossierError("fact_conflicts_invalid")
    conflict = next((item for item in conflicts if isinstance(item, Mapping) and item.get("attribute") == attribute), None)
    if conflict is None:
        raise ProductDossierError("fact_conflict_not_found")
    if conflict.get("status") == "resolved":
        raise ProductDossierError("fact_conflict_already_resolved")
    if selected_fact_index not in conflict.get("fact_indexes", []):
        raise ProductDossierError("selected_fact_not_in_conflict")
    known_refs = set(conflict.get("evidence_refs", []))
    if any(ref not in known_refs for ref in refs):
        raise ProductDossierError("conflict_evidence_not_linked")
    conflict["status"] = "resolved"
    conflict["resolution"] = {"selected_fact_index": selected_fact_index, "rationale": rationale,
                               "evidence_refs": refs}
    result = deepcopy(dict(dossier))
    result["fact_conflicts"] = conflicts
    result["missing_data"] = [item for item in result.get("missing_data", []) if item != f"fact_conflict:{attribute}"]
    result["version"] = expected_version + 1
    if isinstance(result.get("history"), Mapping):
        result["history"] = {**result["history"], "version": expected_version + 1}
    if result.get("status") == "waiting_data" and not result["missing_data"]:
        result["status"] = "observed"
    return result


__all__ = ["ProductDossierError", "build_product_dossier", "append_history", "paginate_dossier_history",
           "resolve_product_fact_conflict"]
