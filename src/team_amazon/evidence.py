"""Evidências, fatos e recuperação com citações (SPEC-04)."""

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from hashlib import sha256

from .contracts import DomainError


@dataclass(frozen=True)
class Evidence:
    id: str
    operation_id: str
    source_type: str
    source_ref: str
    observed_at: datetime
    collected_at: datetime
    classification: str
    checksum: str
    access_scope: str = "operation"
    status: str = "active"


@dataclass(frozen=True)
class Fact:
    subject: str
    attribute: str
    value: object
    provenance_ids: tuple[str, ...]
    status: str = "declared"
    validity: str = "current"
    revision: int = 1


class EvidenceStore:
    ALLOWED_TYPES = {"text/csv", "application/pdf", "image/png", "image/jpeg", "application/json"}

    def __init__(self, max_bytes: int = 10_000_000) -> None:
        self.max_bytes = max_bytes
        self.evidence: dict[str, Evidence] = {}
        self.facts: dict[tuple[str, str], Fact] = {}
        self.conflicts: list[tuple[Fact, Fact]] = []

    def attach(self, evidence_id: str, operation_id: str, source_type: str, source_ref: str, content: bytes, classification: str = "document") -> Evidence:
        if source_type not in self.ALLOWED_TYPES or len(content) > self.max_bytes:
            raise DomainError("evidence_rejected", "Tipo ou tamanho de evidência não permitido.")
        now = datetime.now(timezone.utc)
        item = Evidence(evidence_id, operation_id, source_type, source_ref, now, now, classification, sha256(content).hexdigest())
        self.evidence[evidence_id] = item
        return item

    def assert_fact(self, fact: Fact) -> Fact:
        key = (fact.subject, fact.attribute)
        current = self.facts.get(key)
        if current and current.value != fact.value:
            self.conflicts.append((current, fact))
            return replace(fact, status="disputed")
        self.facts[key] = fact
        return fact

    def retrieve(self, operation_id: str, subject: str, attribute: str) -> dict:
        fact = self.facts.get((subject, attribute))
        if not fact or not all(self.evidence.get(e) and self.evidence[e].operation_id == operation_id for e in fact.provenance_ids):
            return {"facts": [], "citations": [], "conflicts": []}
        return {"facts": [fact], "citations": [self.evidence[e] for e in fact.provenance_ids], "conflicts": [c for c in self.conflicts if c[0].subject == subject]}

    def archive(self, evidence_id: str) -> Evidence:
        item = self.evidence[evidence_id]
        archived = replace(item, status="archived")
        self.evidence[evidence_id] = archived
        return archived

    def request_discard(self, evidence_id: str, *, retention_expired: bool, policy_approved: bool) -> dict:
        """Never silently delete; keep a minimum tombstone/reference."""
        if not retention_expired or not policy_approved:
            return {"status": "retained", "evidence_id": evidence_id, "reason": "retention_policy"}
        item = self.evidence[evidence_id]
        self.evidence[evidence_id] = replace(item, status="discarded")
        return {"status": "discarded", "evidence_id": evidence_id, "checksum": item.checksum}

