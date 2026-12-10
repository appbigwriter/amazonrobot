"""Contratos puros para componentes SPEC-44..48."""

from dataclasses import dataclass
from typing import Iterable

from .contracts import DomainError


def merge_draft_values(base: dict, local: dict, remote: dict) -> dict:
    """Three-way merge draft fields without silently choosing a conflict.

    A field changed only on one side is merged automatically. A field changed
    differently on both sides is returned in ``conflicts`` and omitted from the
    merged values so a reviewer must choose explicitly.
    """
    if not all(isinstance(item, dict) for item in (base, local, remote)):
        raise DomainError("draft_values_invalid", "Valores de rascunho inválidos.")
    merged: dict = {}
    conflicts: list[dict] = []
    for field in sorted(set(base) | set(local) | set(remote)):
        ancestor = base.get(field)
        mine = local.get(field)
        theirs = remote.get(field)
        if mine == theirs:
            if field in local or field in remote:
                merged[field] = mine
        elif mine == ancestor:
            if field in remote:
                merged[field] = theirs
        elif theirs == ancestor:
            if field in local:
                merged[field] = mine
        else:
            conflicts.append({"field": field, "base": ancestor, "local": mine, "remote": theirs})
    return {"status": "conflict" if conflicts else "merged", "values": merged, "conflicts": conflicts}


@dataclass(frozen=True)
class AuditTimelineEvent:
    event_id: str
    occurred_at: str
    actor: str
    result: str
    correlation_id: str | None = None
    late: bool = False


@dataclass(frozen=True)
class TimelineView:
    events: tuple[AuditTimelineEvent, ...]
    coverage: str = "complete"
    stale: bool = False

    @classmethod
    def from_events(cls, events: Iterable[AuditTimelineEvent], *, coverage: str = "complete", stale: bool = False):
        return cls(tuple(sort_timeline(events)), coverage, stale)

    def detail(self, event_id: str, *, authorized: bool) -> AuditTimelineEvent:
        if not authorized:
            raise DomainError("reference_denied", "Referência não autorizada.")
        for event in self.events:
            if event.event_id == event_id:
                return event
        raise DomainError("event_not_found", "Evento não encontrado.")


def sort_timeline(events: Iterable[AuditTimelineEvent]) -> list[AuditTimelineEvent]:
    return sorted(events, key=lambda e: (e.occurred_at, e.event_id))


def filter_timeline(events: Iterable[AuditTimelineEvent], *, result: str | None = None, actor: str | None = None) -> list[AuditTimelineEvent]:
    """Filter without changing the stable order or dropping context."""
    return sort_timeline(e for e in events if (result is None or e.result == result) and (actor is None or e.actor == actor))


def paginate_timeline(events: Iterable[AuditTimelineEvent], *, cursor: int = 0, size: int = 25) -> tuple[list[AuditTimelineEvent], int | None]:
    ordered = sort_timeline(events)
    page = ordered[cursor:cursor + size]
    next_cursor = cursor + size if cursor + size < len(ordered) else None
    return page, next_cursor


@dataclass
class PauseState:
    status: str = "active"
    generation: int = 1
    retained: int = 0
    in_flight: int = 0
    uncertain: int = 0


class PauseController:
    def __init__(self) -> None:
        self.state = PauseState()
        self._requests: set[str] = set()

    def request(self, key: str) -> PauseState:
        if key in self._requests:
            return self.state
        self._requests.add(key)
        self.state.status = "requested"
        return self.state

    def confirm(self, key: str) -> PauseState:
        if key not in self._requests:
            raise DomainError("pause_not_requested", "Pausa não foi solicitada.")
        self.state.status = "paused"
        return self.state

    def resume(self, expected_generation: int) -> PauseState:
        if expected_generation != self.state.generation:
            raise DomainError("stale_generation", "Retomada exige releitura da geração atual.")
        self.state.generation += 1
        self.state.status = "active"
        return self.state

    def snapshot(self, *, current_generation: int | None = None) -> dict:
        return {"state": self.state, "stale": current_generation is not None and current_generation != self.state.generation}

    def resume_checked(self, expected_generation: int, *, authorized: bool, budget_valid: bool) -> PauseState:
        if not authorized:
            raise DomainError("resume_not_authorized", "Retomada exige autorização atual.")
        if not budget_valid:
            raise DomainError("budget_revalidation_required", "Retomada exige releitura do orçamento.")
        return self.resume(expected_generation)


@dataclass(frozen=True)
class BudgetEnvelope:
    limit: float
    observed_spend: float
    pending_estimate: float
    reservations: float
    safety_margin: float
    available_exposure: float
    currency: str
    quality: str = "confirmed"

    @classmethod
    def calculate(cls, limit: float, observed_spend: float, pending_estimate: float, reservations: float, safety_margin: float, currency: str, quality: str = "confirmed"):
        available = limit - observed_spend - pending_estimate - reservations - safety_margin
        return cls(limit, observed_spend, pending_estimate, reservations, safety_margin, available, currency, quality)

    @classmethod
    def consolidate(cls, left: "BudgetEnvelope", right: "BudgetEnvelope") -> "BudgetEnvelope":
        if left.currency != right.currency:
            raise DomainError("incompatible_currency", "Envelopes de moedas diferentes não podem ser somados.")
        return cls.calculate(left.limit + right.limit, left.observed_spend + right.observed_spend, left.pending_estimate + right.pending_estimate, left.reservations + right.reservations, left.safety_margin + right.safety_margin, left.currency, "estimated" if "estimated" in (left.quality, right.quality) else left.quality)


@dataclass(frozen=True)
class FieldError:
    field: str
    message: str


class ValidatedForm:
    def __init__(self, schema: dict[str, dict]) -> None:
        self.schema = schema

    def validate(self, values: dict) -> tuple[dict, list[FieldError]]:
        errors: list[FieldError] = []
        for name, rules in self.schema.items():
            value = values.get(name)
            if rules.get("required") and (value is None or value == ""):
                errors.append(FieldError(name, "Campo obrigatório."))
            if value is not None and rules.get("type") and not isinstance(value, rules["type"]):
                errors.append(FieldError(name, "Tipo inválido."))
        return dict(values), errors

    def validate_upload(self, filename: str, content_type: str, size: int, *, max_bytes: int = 10_000_000) -> dict:
        allowed = {"text/csv", "application/pdf", "image/png", "image/jpeg", "application/json"}
        if content_type not in allowed or size > max_bytes:
            return {"status": "rejected", "progress": 0, "proof_available": False, "reason": "type_or_size"}
        return {"status": "ready", "progress": 0, "proof_available": False, "filename": filename}

    @staticmethod
    def confirm_upload(upload: dict, evidence_id: str | None) -> dict:
        if upload.get("status") != "ready" or not evidence_id:
            return {**upload, "status": "draft", "proof_available": False}
        return {**upload, "status": "confirmed", "progress": 100, "proof_available": True, "evidence_id": evidence_id}


class DraftStore:
    """Optimistic draft storage with explicit conflict instead of overwrite."""

    def __init__(self) -> None:
        self._drafts: dict[str, tuple[int, dict]] = {}

    def save(self, draft_id: str, values: dict, *, expected_revision: int = 0) -> dict:
        current_revision, _ = self._drafts.get(draft_id, (0, {}))
        if expected_revision != current_revision:
            raise DomainError("draft_conflict", "Rascunho foi alterado por outra pessoa.")
        revision = current_revision + 1
        self._drafts[draft_id] = (revision, dict(values))
        return {"draft_id": draft_id, "revision": revision, "values": dict(values), "status": "draft"}

    def read(self, draft_id: str) -> dict:
        revision, values = self._drafts[draft_id]
        return {"draft_id": draft_id, "revision": revision, "values": dict(values), "status": "draft"}

    def merge(self, draft_id: str, base_values: dict, local_values: dict) -> dict:
        """Merge against the latest remote revision, never overwriting conflicts."""
        if draft_id not in self._drafts:
            raise DomainError("draft_not_found", "Rascunho não encontrado.")
        current_revision, remote_values = self._drafts[draft_id]
        result = merge_draft_values(base_values, local_values, remote_values)
        if result["conflicts"]:
            return {"draft_id": draft_id, "revision": current_revision,
                    "status": "conflict", "values": dict(remote_values),
                    "merged_values": result["values"], "conflicts": result["conflicts"]}
        revision = current_revision + 1
        self._drafts[draft_id] = (revision, dict(result["values"]))
        return {"draft_id": draft_id, "revision": revision, "status": "merged",
                "values": dict(result["values"]), "conflicts": []}


class ContextualListingSchema:
    def __init__(self, attributes: dict[str, dict], *, confirmed: bool, source: str):
        self.attributes = attributes
        self.confirmed = confirmed
        self.source = source

    def validate(self, values: dict) -> dict:
        missing = [name for name, rules in self.attributes.items() if rules.get("required") and name not in values]
        unknown = [name for name in values if name not in self.attributes]
        return {"valid": self.confirmed and not missing and not unknown, "missing": missing, "unknown": unknown, "source": self.source, "status": "confirmed" if self.confirmed else "pending"}


@dataclass(frozen=True)
class BoardCard:
    id: str
    title: str
    status: str
    assignee: str
    priority: int
    blocked_by: tuple[str, ...] = ()
    version: int = 1


class TaskBoard:
    def __init__(self, cards: Iterable[BoardCard] = ()) -> None:
        self.cards = {c.id: c for c in cards}

    def transition(self, card_id: str, status: str, *, expected_version: int | None = None, has_evidence: bool = False) -> BoardCard:
        card = self.cards[card_id]
        if expected_version is not None and expected_version != card.version:
            raise DomainError("stale_card", "Cartão foi atualizado por outra pessoa.")
        if card.blocked_by and status in {"in_progress", "completed"}:
            raise DomainError("blocked_dependency", "Dependência pendente impede a transição.")
        if status == "completed" and not has_evidence:
            raise DomainError("verification_required", "Cartão exige evidência para concluir.")
        updated = BoardCard(card.id, card.title, status, card.assignee, card.priority, card.blocked_by, card.version + 1)
        self.cards[card_id] = updated
        return updated

    def visible_cards(self, *, status: str | None = None) -> list[BoardCard]:
        """Keep blocked dependency cards visible even when filtering status."""
        return [card for card in self.cards.values() if status is None or card.status == status or card.blocked_by]

    def reassign(self, card_id: str, assignee: str, *, expected_version: int) -> BoardCard:
        card = self.cards[card_id]
        if expected_version != card.version:
            raise DomainError("stale_card", "Cartão foi atualizado por outra pessoa.")
        updated = BoardCard(card.id, card.title, card.status, assignee, card.priority, card.blocked_by, card.version + 1)
        self.cards[card_id] = updated
        return updated

