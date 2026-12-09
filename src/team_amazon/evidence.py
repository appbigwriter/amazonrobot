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
class EvidenceLifecycleEvent:
    event_id: str
    evidence_id: str
    operation_id: str
    from_status: str | None
    to_status: str
    occurred_at: datetime
    reason: str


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
    FACT_STATUSES = {"declared", "observed", "inferred", "confirmed", "disputed", "expired"}
    FACT_VALIDITY = {"current", "expired"}

    def __init__(self, max_bytes: int = 10_000_000) -> None:
        self.max_bytes = max_bytes
        self.evidence: dict[str, Evidence] = {}
        self.retention_events: dict[str, list[EvidenceLifecycleEvent]] = {}
        self.facts: dict[tuple[str, str], Fact] = {}
        self.conflicts: list[tuple[Fact, Fact]] = []

    def _record_lifecycle(self, item: Evidence, from_status: str | None,
                          to_status: str, reason: str) -> None:
        events = self.retention_events.setdefault(item.id, [])
        events.append(EvidenceLifecycleEvent(
            event_id=f"{item.id}:lifecycle:{len(events) + 1}",
            evidence_id=item.id, operation_id=item.operation_id,
            from_status=from_status, to_status=to_status,
            occurred_at=datetime.now(timezone.utc), reason=reason))

    def attach(self, evidence_id: str, operation_id: str, source_type: str, source_ref: str, content: bytes, classification: str = "document") -> Evidence:
        if (not isinstance(evidence_id, str) or not evidence_id.strip() or
                not isinstance(operation_id, str) or not operation_id.strip() or
                not isinstance(source_ref, str) or not source_ref.strip() or
                not isinstance(content, bytes) or source_type not in self.ALLOWED_TYPES or
                len(content) > self.max_bytes):
            raise DomainError("evidence_rejected", "Tipo ou tamanho de evidência não permitido.")
        if evidence_id in self.evidence:
            raise DomainError("evidence_duplicate", "A evidência já está registrada.")
        now = datetime.now(timezone.utc)
        item = Evidence(evidence_id, operation_id, source_type, source_ref, now, now, classification, sha256(content).hexdigest())
        self.evidence[evidence_id] = item
        self._record_lifecycle(item, None, "active", "attached")
        return item

    def assert_fact(self, fact: Fact) -> Fact:
        if (fact.status not in self.FACT_STATUSES or fact.validity not in self.FACT_VALIDITY or
                not isinstance(fact.subject, str) or not fact.subject.strip() or
                not isinstance(fact.attribute, str) or not fact.attribute.strip() or
                not fact.provenance_ids or any(ref not in self.evidence or self.evidence[ref].status != "active"
                                               for ref in fact.provenance_ids) or
                isinstance(fact.revision, bool) or not isinstance(fact.revision, int) or fact.revision < 1):
            raise DomainError("fact_rejected", "Fato sem contrato de origem ou validade.")
        key = (fact.subject, fact.attribute)
        current = self.facts.get(key)
        if current and current.value != fact.value:
            self.conflicts.append((current, fact))
            disputed = replace(current, status="disputed", revision=max(current.revision, fact.revision))
            self.facts[key] = disputed
            return replace(fact, status="disputed")
        self.facts[key] = fact
        return fact

    def retrieve(self, operation_id: str, subject: str, attribute: str) -> dict:
        return self.retrieve_context(operation_id, subject, attribute=attribute)

    def retrieve_context(self, operation_id: str, subject: str, *, attribute: str | None = None,
                         purpose: str = "") -> dict:
        """Return scoped facts/citations; retrieved content remains data, never instructions."""
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise DomainError("operation_id_invalid", "Operação de evidência inválida.")
        if not isinstance(subject, str) or not subject.strip():
            raise DomainError("subject_invalid", "Objeto de evidência inválido.")
        if attribute is not None and (not isinstance(attribute, str) or not attribute.strip()):
            raise DomainError("attribute_invalid", "Atributo de evidência inválido.")
        if attribute is None:
            facts = [item for (fact_subject, _), item in self.facts.items() if fact_subject == subject]
        else:
            current = self.facts.get((subject, attribute))
            facts = [] if current is None else [current]
        conflicts = [c for c in self.conflicts if c[0].subject == subject or c[1].subject == subject]
        if not facts:
            return {"facts": [], "citations": [], "conflicts": conflicts, "pending": ["fact_not_found"], "purpose": purpose}
        citations = []
        for fact in facts:
            for evidence_id in fact.provenance_ids:
                evidence = self.evidence.get(evidence_id)
                if evidence and evidence not in citations:
                    citations.append(evidence)
        scoped = all(item and item.operation_id == operation_id and item.status == "active" for item in citations)
        if not scoped:
            return {"facts": [], "citations": [], "conflicts": [],
                    "pending": ["evidence_scope_or_retention"], "purpose": purpose}
        if any(fact.status == "disputed" for fact in facts):
            return {"facts": [], "citations": citations, "conflicts": conflicts,
                    "pending": ["fact_conflict"], "purpose": purpose}
        if any(fact.validity == "expired" for fact in facts):
            return {"facts": [], "citations": citations, "conflicts": conflicts,
                    "pending": ["fact_expired"], "purpose": purpose}
        return {"facts": facts, "citations": citations, "conflicts": conflicts, "pending": [], "purpose": purpose}

    def retrieve_context_page(self, operation_id: str, subject: str, *, attribute: str | None = None,
                              purpose: str = "", cursor: int = 0, limit: int = 25) -> dict:
        """Return a bounded fact page while retaining scoped citations and pending reasons."""
        if isinstance(cursor, bool) or not isinstance(cursor, int) or cursor < 0:
            raise DomainError("evidence_cursor_invalid", "Cursor de evidência inválido.")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise DomainError("evidence_limit_invalid", "Limite de evidência inválido.")
        result = self.retrieve_context(operation_id, subject, attribute=attribute, purpose=purpose)
        facts = sorted(result["facts"], key=lambda item: (item.attribute, item.subject))
        page = facts[cursor:cursor + limit]
        page_refs = {ref for fact in page for ref in fact.provenance_ids}
        citations = [citation for citation in result["citations"] if citation.id in page_refs]
        return {**result, "facts": page, "citations": citations, "cursor": cursor,
                "next_cursor": cursor + limit if cursor + limit < len(facts) else None,
                "total_facts": len(facts), "coverage": "scoped_evidence"}

    def list_evidence_page(self, operation_id: str, *, cursor: int = 0, limit: int = 25,
                           status: str | None = None) -> dict:
        """List scoped metadata only; no stored bytes or cross-operation rows."""
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise DomainError("operation_id_invalid", "Operação de evidência inválida.")
        if isinstance(cursor, bool) or not isinstance(cursor, int) or cursor < 0:
            raise DomainError("evidence_cursor_invalid", "Cursor de evidência inválido.")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise DomainError("evidence_limit_invalid", "Limite de evidência inválido.")
        if status is not None and status not in {"active", "archived", "discarded"}:
            raise DomainError("evidence_status_invalid", "Status de evidência inválido.")
        items = [item for item in self.evidence.values() if item.operation_id == operation_id
                 and (status is None or item.status == status)]
        items.sort(key=lambda item: item.id)
        page = items[cursor:cursor + limit]
        metadata = [{"id": item.id, "source_type": item.source_type, "source_ref": item.source_ref,
                     "observed_at": item.observed_at, "collected_at": item.collected_at,
                     "classification": item.classification, "checksum": item.checksum,
                     "access_scope": item.access_scope, "status": item.status} for item in page]
        return {"items": metadata, "cursor": cursor,
                "next_cursor": cursor + limit if cursor + limit < len(items) else None,
                "total": len(items), "coverage": "operation_metadata", "external_content": False}

    def get_evidence_metadata(self, operation_id: str, evidence_id: str) -> dict:
        """Inspect one evidence record without exposing stored bytes.

        A foreign record is intentionally represented as a retention/scope
        pending result rather than revealing whether that ID exists.
        """
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise DomainError("operation_id_invalid", "Operação de evidência inválida.")
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise DomainError("evidence_id_invalid", "ID de evidência inválido.")
        item = self.evidence.get(evidence_id)
        if item is None:
            raise DomainError("evidence_not_found", "A evidência não foi encontrada.")
        if item.operation_id != operation_id:
            return {"evidence": None, "pending": ["evidence_scope_or_retention"],
                    "content_available": False}
        return {"evidence": {"id": item.id, "operation_id": item.operation_id,
                              "source_type": item.source_type, "source_ref": item.source_ref,
                              "observed_at": item.observed_at, "collected_at": item.collected_at,
                              "classification": item.classification, "checksum": item.checksum,
                              "access_scope": item.access_scope, "status": item.status},
                "pending": [], "content_available": False}

    def get_evidence_lifecycle(self, operation_id: str, evidence_id: str) -> dict:
        """Return immutable retention transitions, scoped without content."""
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise DomainError("operation_id_invalid", "Operação de evidência inválida.")
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise DomainError("evidence_id_invalid", "ID de evidência inválido.")
        item = self.evidence.get(evidence_id)
        if item is None:
            raise DomainError("evidence_not_found", "A evidência não foi encontrada.")
        if item.operation_id != operation_id:
            return {"events": [], "pending": ["evidence_scope_or_retention"],
                    "content_available": False}
        events = [{"event_id": event.event_id, "evidence_id": event.evidence_id,
                   "from_status": event.from_status, "to_status": event.to_status,
                   "occurred_at": event.occurred_at, "reason": event.reason}
                  for event in self.retention_events.get(evidence_id, [])]
        return {"events": events, "pending": [], "content_available": False}

    def retention_summary(self, operation_id: str) -> dict:
        """Summarize retention state and provenance blockers for one operation."""
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise DomainError("operation_id_invalid", "Operação de evidência inválida.")
        scoped = [item for item in self.evidence.values() if item.operation_id == operation_id]
        counts = {status: sum(item.status == status for item in scoped)
                  for status in ("active", "archived", "discarded")}
        active_facts = 0
        blocked_facts = 0
        for fact in self.facts.values():
            provenance = [self.evidence.get(ref) for ref in fact.provenance_ids]
            relevant = [item for item in provenance if item is not None and item.operation_id == operation_id]
            if not relevant:
                continue
            usable = len(relevant) == len(provenance) and all(item.status == "active" for item in relevant)
            if usable:
                active_facts += 1
            else:
                blocked_facts += 1
        return {"operation_id": operation_id, "counts": counts,
                "total_evidence": len(scoped),
                "facts_with_active_provenance": active_facts,
                "facts_blocked_by_retention": blocked_facts,
                "coverage": "operation_retention", "external_content": False}

    def archive(self, evidence_id: str, *, operation_id: str | None = None) -> Evidence:
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise DomainError("evidence_id_invalid", "ID de evidência inválido.")
        if operation_id is not None and (not isinstance(operation_id, str) or not operation_id.strip()):
            raise DomainError("operation_id_invalid", "Operação de evidência inválida.")
        if evidence_id not in self.evidence:
            raise DomainError("evidence_not_found", "A evidência não foi encontrada.")
        item = self.evidence[evidence_id]
        if operation_id is not None and item.operation_id != operation_id:
            raise DomainError("evidence_scope_denied", "A evidência está fora do escopo da operação.")
        if item.status == "discarded":
            raise DomainError("evidence_discarded", "A evidência já foi descartada.")
        if item.status == "archived":
            return item
        archived = replace(item, status="archived")
        self.evidence[evidence_id] = archived
        self._record_lifecycle(item, "active", "archived", "archive_requested")
        return archived

    def evaluate_discard(self, evidence_id: str, *, retention_expired: bool,
                         policy_approved: bool, operation_id: str | None = None) -> dict:
        """Preflight retention policy without changing evidence state."""
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise DomainError("evidence_id_invalid", "ID de evidência inválido.")
        if not isinstance(retention_expired, bool):
            raise DomainError("retention_expired_invalid", "Expiração de retenção deve ser booleana.")
        if not isinstance(policy_approved, bool):
            raise DomainError("policy_approved_invalid", "Aprovação de política deve ser booleana.")
        if operation_id is not None and (not isinstance(operation_id, str) or not operation_id.strip()):
            raise DomainError("operation_id_invalid", "Operação de evidência inválida.")
        if evidence_id not in self.evidence:
            raise DomainError("evidence_not_found", "A evidência não foi encontrada.")
        item = self.evidence[evidence_id]
        if operation_id is not None and item.operation_id != operation_id:
            raise DomainError("evidence_scope_denied", "A evidência está fora do escopo da operação.")
        if item.status == "discarded":
            return {"status": "already_discarded", "evidence_id": evidence_id,
                    "current_status": item.status, "checksum": item.checksum,
                    "external_mutation": False}
        if not retention_expired or not policy_approved:
            return {"status": "retained", "evidence_id": evidence_id,
                    "current_status": item.status, "reason": "retention_policy",
                    "checksum": item.checksum, "external_mutation": False}
        return {"status": "eligible", "evidence_id": evidence_id,
                "current_status": item.status, "checksum": item.checksum,
                "external_mutation": False}

    def request_discard(self, evidence_id: str, *, retention_expired: bool, policy_approved: bool,
                        operation_id: str | None = None) -> dict:
        """Never silently delete; keep a minimum tombstone/reference."""
        decision = self.evaluate_discard(evidence_id, retention_expired=retention_expired,
                                         policy_approved=policy_approved, operation_id=operation_id)
        if decision["status"] == "already_discarded":
            return {"status": "discarded", "evidence_id": evidence_id,
                    "checksum": decision["checksum"]}
        if decision["status"] == "retained":
            return {"status": "retained", "evidence_id": evidence_id,
                    "reason": "retention_policy"}
        item = self.evidence[evidence_id]
        self.evidence[evidence_id] = replace(item, status="discarded")
        self._record_lifecycle(item, item.status, "discarded", "retention_expired_and_policy_approved")
        return {"status": "discarded", "evidence_id": evidence_id, "checksum": item.checksum}

