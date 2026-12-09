"""Versioned onboarding and adaptive interview contracts (SPEC-11)."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any


class OnboardingError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


_SOURCES = {"provided", "observed", "imported", "assisted"}
_REQUIRED = ("marketplace_id", "objective", "products", "sources")
_CONTEXT_KEYS = ("operation_id", "account_id", "marketplace_id")


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OnboardingError(code)
    return value.strip()


def _validate_attached_context(session: Mapping[str, Any], incoming: Any, code: str) -> dict[str, Any]:
    if incoming is None:
        incoming = {}
    if not isinstance(incoming, Mapping):
        raise OnboardingError(f"{code}_invalid")
    session_context = session.get("context", {})
    if not isinstance(session_context, Mapping):
        raise OnboardingError("context_required")
    for key in _CONTEXT_KEYS:
        value = incoming.get(key)
        if value is not None and value != session_context.get(key):
            raise OnboardingError(f"{code}_mismatch")
    return deepcopy(dict(session_context))


def create_onboarding_session(*, session_id: str, context: Mapping[str, Any], operation_name: str | None = None) -> dict[str, Any]:
    """Create a serializable draft; the persistence adapter owns storage."""
    session_id = _text(session_id, "session_id_required")
    if not isinstance(context, Mapping):
        raise OnboardingError("context_required")
    operation_id = _text(context.get("operation_id"), "operation_id_required")
    account_id = _text(context.get("account_id"), "account_id_required")
    marketplace_id = context.get("marketplace_id")
    if marketplace_id is not None:
        marketplace_id = _text(marketplace_id, "marketplace_id_invalid")
    return {"session_id": session_id, "context": {"operation_id": operation_id, "account_id": account_id,
                                                     "marketplace_id": marketplace_id},
            "operation_name": operation_name, "answers": {}, "products": [], "sources": [],
            "contradictions": [], "revision": 1, "status": "draft",
            "missing_data": list(_REQUIRED), "external_mutation": "not_executed"}


def save_onboarding_answer(session: Mapping[str, Any], *, field: str, value: Any, source_type: str,
                           source_ref: str, expected_revision: int) -> dict[str, Any]:
    """Save one answer with optimistic revision and explicit provenance."""
    if not isinstance(session, Mapping):
        raise OnboardingError("session_required")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise OnboardingError("expected_revision_invalid")
    if session.get("revision") != expected_revision:
        raise OnboardingError("session_revision_conflict")
    field = _text(field, "field_required")
    if source_type not in _SOURCES:
        raise OnboardingError("source_type_invalid")
    source_ref = _text(source_ref, "source_ref_required")
    result = deepcopy(dict(session))
    answers = dict(result.get("answers", {}))
    previous = answers.get(field)
    unknown = value is None or value == "not_known" or (isinstance(value, Mapping) and value.get("status") == "unknown")
    if field == "marketplace_id" and not unknown:
        value = _text(value, "marketplace_id_invalid")
    answer = {"value": None if unknown else value, "known": not unknown, "source_type": source_type, "source_ref": source_ref}
    if previous and previous.get("known") and answer["known"] and previous.get("value") != answer["value"]:
        result.setdefault("contradictions", []).append({"field": field, "previous": previous, "current": answer})
    answers[field] = answer
    result["answers"] = answers
    result["revision"] = expected_revision + 1
    result["missing_data"] = _missing(result)
    result["status"] = "waiting_data" if result["missing_data"] or result.get("contradictions") else "draft"
    return result


def add_onboarding_product(session: Mapping[str, Any], *, product: Mapping[str, Any], expected_revision: int) -> dict[str, Any]:
    """Attach a context-bound product identity without merging SKU globally."""
    if not isinstance(session, Mapping):
        raise OnboardingError("session_required")
    if not isinstance(product, Mapping):
        raise OnboardingError("product_required")
    product_context = _validate_attached_context(session, product, "product_context")
    product_id = _text(product.get("product_id"), "product_id_required")
    result = deepcopy(dict(session))
    if result.get("revision") != expected_revision:
        raise OnboardingError("session_revision_conflict")
    products = list(result.get("products", []))
    if any(item.get("product_id") == product_id for item in products):
        return result
    products.append({"product_id": product_id, "asin": product.get("asin"), "sku": product.get("sku"),
                     "source_ref": _text(product.get("source_ref"), "product_source_ref_required"),
                     "context": product_context})
    result["products"] = products
    result["revision"] = expected_revision + 1
    result["missing_data"] = _missing(result)
    result["status"] = "waiting_data" if result["missing_data"] or result.get("contradictions") else "draft"
    return result


def add_onboarding_source(session: Mapping[str, Any], *, source: Mapping[str, Any], expected_revision: int) -> dict[str, Any]:
    """Attach an authorized source with optimistic revision and stable dedupe."""
    if not isinstance(session, Mapping):
        raise OnboardingError("session_required")
    if not isinstance(source, Mapping):
        raise OnboardingError("source_required")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise OnboardingError("expected_revision_invalid")
    if session.get("revision") != expected_revision:
        raise OnboardingError("session_revision_conflict")
    source_ref = _text(source.get("source_ref"), "source_ref_required")
    source_context = _validate_attached_context(session, source.get("context", source), "source_context")
    mode = source.get("mode", source.get("source_type"))
    if mode not in _SOURCES:
        raise OnboardingError("source_type_invalid")
    sources = list(session.get("sources", []))
    existing = next((item for item in sources if isinstance(item, Mapping) and item.get("source_ref") == source_ref), None)
    if existing is not None:
        if existing.get("mode") != mode:
            raise OnboardingError("source_conflict")
        return deepcopy(dict(session))
    result = deepcopy(dict(session))
    sources.append({"source_ref": source_ref, "mode": mode, "label": source.get("label"),
                    "scope": source.get("scope"), "status": source.get("status", "available"),
                    "context": source_context})
    result["sources"] = sources
    result["revision"] = expected_revision + 1
    result["missing_data"] = _missing(result)
    result["status"] = "waiting_data" if result["missing_data"] or result.get("contradictions") else "draft"
    return result


def resolve_onboarding_contradiction(session: Mapping[str, Any], *, field: str, value: Any,
                                     source_type: str, source_ref: str, expected_revision: int) -> dict[str, Any]:
    """Select a cited answer for one contradiction; never silently merge values."""
    if not isinstance(session, Mapping):
        raise OnboardingError("session_required")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise OnboardingError("expected_revision_invalid")
    if session.get("revision") != expected_revision:
        raise OnboardingError("session_revision_conflict")
    field = _text(field, "field_required")
    if source_type not in _SOURCES:
        raise OnboardingError("source_type_invalid")
    source_ref = _text(source_ref, "source_ref_required")
    contradictions = list(session.get("contradictions", []))
    conflict = next((item for item in contradictions if isinstance(item, Mapping) and item.get("field") == field), None)
    if conflict is None:
        raise OnboardingError("contradiction_not_found")
    candidates = [conflict.get("previous"), conflict.get("current")]
    if not any(isinstance(candidate, Mapping) and candidate.get("source_ref") == source_ref for candidate in candidates):
        raise OnboardingError("source_not_in_contradiction")
    result = deepcopy(dict(session))
    answers = dict(result.get("answers", {}))
    unknown = value is None or value == "not_known" or (isinstance(value, Mapping) and value.get("status") == "unknown")
    answers[field] = {"value": None if unknown else value, "known": not unknown,
                      "source_type": source_type, "source_ref": source_ref}
    result["answers"] = answers
    result["contradictions"] = [item for item in contradictions if not isinstance(item, Mapping) or item.get("field") != field]
    result["revision"] = expected_revision + 1
    result["missing_data"] = _missing(result)
    result["status"] = "waiting_data" if result["missing_data"] or result.get("contradictions") else "draft"
    result.setdefault("resolution_history", []).append({"field": field, "source_ref": source_ref, "value": answers[field]["value"]})
    return result


def _missing(session: Mapping[str, Any]) -> list[str]:
    answers = session.get("answers", {})
    missing: list[str] = []
    if not session.get("context", {}).get("marketplace_id") and not answers.get("marketplace_id", {}).get("known"):
        missing.append("marketplace_id")
    for field in ("objective",):
        if not answers.get(field, {}).get("known"):
            missing.append(field)
    if not session.get("products"):
        missing.append("products")
    if not session.get("sources") and not answers.get("sources", {}).get("known"):
        missing.append("sources")
    return list(dict.fromkeys(missing))


def next_onboarding_questions(session: Mapping[str, Any]) -> dict[str, Any]:
    """Ask only for unresolved fields; contradictions get a resolution question."""
    if not isinstance(session, Mapping):
        raise OnboardingError("session_required")
    questions: list[dict[str, str]] = []
    if session.get("contradictions"):
        for conflict in session["contradictions"]:
            field = conflict["field"]
            questions.append({"question_id": f"resolve:{field}", "field": field,
                              "purpose": "resolve_contradiction",
                              "question": f"Qual valor de {field} deve prevalecer e qual fonte comprova?"})
    for field in _missing(session):
        if field == "marketplace_id":
            question = "Em qual marketplace a operação será analisada?"
        elif field == "objective":
            question = "Qual objetivo principal deve orientar o diagnóstico?"
        elif field == "products":
            question = "Quais produtos/ASINs/SKUs devem ser priorizados?"
        else:
            question = "Quais fontes autorizadas estão disponíveis?"
        questions.append({"question_id": f"missing:{field}", "field": field,
                          "purpose": "fill_missing_data", "question": question})
    return {"status": "questions_required" if questions else "complete", "questions": questions,
            "question_ids": [question["question_id"] for question in questions],
            "missing_data": _missing(session), "external_mutation": "not_executed"}


def prepare_diagnostic(session: Mapping[str, Any], *, command_id: str, access_available: bool) -> dict[str, Any]:
    """Prepare an idempotent diagnostic command; no specialist executes here."""
    if not isinstance(session, Mapping):
        raise OnboardingError("session_required")
    command_id = _text(command_id, "command_id_required")
    raw_commands = session.get("diagnostic_commands", [])
    if not isinstance(raw_commands, list):
        raise OnboardingError("diagnostic_commands_invalid")
    prior = next((item for item in raw_commands
                  if isinstance(item, Mapping) and item.get("command_id") == command_id), None)
    if prior is not None:
        return {"status": prior.get("status"), "command_id": command_id,
                "missing_data": list(prior.get("missing_data", [])),
                "blocking_reasons": list(prior.get("blocking_reasons", prior.get("missing_data", []))),
                **({"alternative": prior["alternative"]} if prior.get("alternative") else {}),
                **({"context": deepcopy(prior["context"])} if prior.get("context") else {}),
                **({"products": deepcopy(prior["products"])} if prior.get("products") else {}),
                "tasks_created": False, "deduplicated": True, "external_mutation": "not_executed"}
    missing = _missing(session)
    if session.get("contradictions"):
        missing.append("contradiction_resolution")
    if not access_available:
        return {"status": "waiting_data", "command_id": command_id, "missing_data": list(dict.fromkeys([*missing, "source_access"])),
                "blocking_reasons": list(dict.fromkeys([*missing, "source_access"])),
                "alternative": "assisted_import", "tasks_created": False, "deduplicated": False, "external_mutation": "not_executed"}
    if missing:
        return {"status": "waiting_data", "command_id": command_id, "missing_data": list(dict.fromkeys(missing)),
                "blocking_reasons": list(dict.fromkeys(missing)),
                "tasks_created": False, "deduplicated": False, "external_mutation": "not_executed"}
    return {"status": "ready_to_start", "command_id": command_id, "missing_data": [],
            "blocking_reasons": [],
            "context": dict(session["context"]), "products": deepcopy(session["products"]),
            "tasks_created": False, "deduplicated": False, "external_mutation": "not_executed"}


def record_diagnostic_preparation(session: Mapping[str, Any], *, prepared: Mapping[str, Any],
                                  expected_revision: int, strict_payload: bool = False) -> dict[str, Any]:
    """Persist a local preparation receipt; repeated command IDs remain one receipt."""
    if not isinstance(session, Mapping):
        raise OnboardingError("session_required")
    if not isinstance(prepared, Mapping):
        raise OnboardingError("prepared_diagnostic_required")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise OnboardingError("expected_revision_invalid")
    if not isinstance(strict_payload, bool):
        raise OnboardingError("strict_payload_invalid")
    if session.get("revision") != expected_revision:
        raise OnboardingError("session_revision_conflict")
    command_id = _text(prepared.get("command_id"), "command_id_required")
    status = prepared.get("status")
    if status not in {"waiting_data", "ready_to_start"}:
        raise OnboardingError("prepared_diagnostic_status_invalid")
    if status == "ready_to_start" and prepared.get("context") != session.get("context"):
        raise OnboardingError("diagnostic_context_mismatch")
    incoming = {"status": status, "missing_data": list(prepared.get("missing_data", [])),
                "blocking_reasons": list(prepared.get("blocking_reasons", prepared.get("missing_data", []))),
                "alternative": prepared.get("alternative"), "context": deepcopy(prepared.get("context")),
                "products": deepcopy(prepared.get("products", []))}
    commands = list(session.get("diagnostic_commands", []))
    if any(not isinstance(item, Mapping) for item in commands):
        raise OnboardingError("diagnostic_commands_invalid")
    existing = next((item for item in commands if isinstance(item, Mapping) and item.get("command_id") == command_id), None)
    if existing is not None:
        if strict_payload:
            existing_payload = {key: deepcopy(existing.get(key)) for key in incoming}
            if existing_payload != incoming:
                raise OnboardingError("diagnostic_payload_conflict")
        return deepcopy(dict(session))
    receipt = {"command_id": command_id, **incoming}
    result = deepcopy(dict(session))
    result["diagnostic_commands"] = [*commands, receipt]
    result["revision"] = expected_revision + 1
    return result


__all__ = ["OnboardingError", "create_onboarding_session", "save_onboarding_answer", "add_onboarding_product",
           "add_onboarding_source", "resolve_onboarding_contradiction", "next_onboarding_questions", "prepare_diagnostic",
           "record_diagnostic_preparation"]
