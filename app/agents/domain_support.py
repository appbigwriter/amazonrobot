"""Shared, deterministic helpers for the domain specialists (SPEC-27..30).

These helpers never read environment values, never call a remote service and
never mutate external state. They only normalize the records supplied in the
agent payload and keep provenance, scope and uncertainty explicit.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

CONTRACT_VERSION = "domain-specialists/1"
PROVENANCE_LABELS = ("fixture", "assisted", "observed")
SEVERITY_ORDER = {"critical": 0, "high": 1, "normal": 2, "low": 3}
FINDING_CLASSES = ("confirmed", "hypothesis", "unavailable")

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_SECRETISH = re.compile(r"\b(?=[A-Za-z0-9_\-]*\d)[A-Za-z0-9_\-]{24,}\b")
_LONG_DIGITS = re.compile(r"\b\d{9,}\b")


def as_list(value: Any) -> list[Any]:
    """Return a list for list/tuple inputs and an empty list for anything else."""
    if isinstance(value, (list, tuple)):
        return list(value)
    return []


def as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def text(value: Any) -> str | None:
    if value is None:
        return None
    clean = str(value).strip()
    return clean or None


def refs(value: Any) -> tuple[str, ...]:
    """Normalize evidence/rule references to a tuple of non-empty strings."""
    if isinstance(value, str):
        value = [value]
    return tuple(str(item).strip() for item in as_list(value) if str(item).strip())


def provenance(record: Mapping[str, Any]) -> str:
    """Return the record label; anything outside the allowed set is ``unlabeled``."""
    label = str(record.get("provenance") or "").strip().lower()
    return label if label in PROVENANCE_LABELS else "unlabeled"


def severity(value: Any, default: str = "normal") -> str:
    label = str(value or "").strip().lower()
    return label if label in SEVERITY_ORDER else default


def classification(value: Any, default: str = "unavailable") -> str:
    label = str(value or "").strip().lower()
    return label if label in FINDING_CLASSES else default


def scope_conflict(record: Mapping[str, Any], scope: Any) -> str | None:
    """Reject records that explicitly belong to another account or marketplace."""
    account = text(record.get("account_id"))
    if account and account != scope.account_id:
        return "account_scope_mismatch"
    marketplace = text(record.get("marketplace_id"))
    if marketplace and marketplace != scope.marketplace_id:
        return "marketplace_scope_mismatch"
    return None


def redact(value: Any) -> str | None:
    """Strip e-mail addresses, long identifiers and token-like strings."""
    raw = text(value)
    if raw is None:
        return None
    raw = _EMAIL.sub("[redacted-email]", raw)
    raw = _SECRETISH.sub("[redacted-token]", raw)
    return _LONG_DIGITS.sub("[redacted-number]", raw)


def stable_hash(value: Any, prefix: str) -> str:
    raw = json.dumps(value, sort_keys=True, default=str, ensure_ascii=False).encode()
    return f"{prefix}-{hashlib.sha1(raw).hexdigest()[:12]}"


def normalize_term(value: Any) -> str:
    return " ".join(str(value or "").casefold().split())


def unique(values: Iterable[Any]) -> list[Any]:
    seen: list[Any] = []
    for item in values:
        if item not in seen:
            seen.append(item)
    return seen


class DomainInputError(ValueError):
    """Raised when a payload is structurally invalid for a domain specialist."""

    def __init__(self, code: str, message: str | None = None) -> None:
        super().__init__(message or code)
        self.code = code


@dataclass
class StatementLedger:
    """Keeps each kind of statement apart so no hypothesis reads as a fact."""

    facts: list[dict[str, Any]] = field(default_factory=list)
    hypotheses: list[dict[str, Any]] = field(default_factory=list)
    recommendations: list[dict[str, Any]] = field(default_factory=list)
    missing_data: list[str] = field(default_factory=list)
    actions_requiring_authorization: list[dict[str, Any]] = field(default_factory=list)

    def fact(self, statement: str, *, source_refs: Iterable[str] = (), **extra: Any) -> None:
        self.facts.append({"statement": statement, "source_refs": list(source_refs), **extra})

    def hypothesis(self, statement: str, *, source_refs: Iterable[str] = (), **extra: Any) -> None:
        self.hypotheses.append({"statement": statement, "source_refs": list(source_refs), **extra})

    def recommend(self, statement: str, *, source_refs: Iterable[str] = (), **extra: Any) -> None:
        self.recommendations.append({"statement": statement, "source_refs": list(source_refs), **extra})

    def action(self, action: str, **extra: Any) -> None:
        self.actions_requiring_authorization.append({"action": action, "authorization_required": True,
                                                     "external_mutation": "not_executed", **extra})

    def to_dict(self, missing: Iterable[str]) -> dict[str, Any]:
        return {"facts": self.facts, "hypotheses": self.hypotheses, "recommendations": self.recommendations,
                "missing_data": unique(list(self.missing_data) + list(missing)),
                "actions_requiring_authorization": self.actions_requiring_authorization}
