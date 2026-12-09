"""Auditoria, saneamento de segredos e limites de IA (SPEC-10)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from copy import deepcopy


@dataclass(frozen=True)
class AuditEvent:
    actor_id: str
    action: str
    object_type: str
    object_id: str
    result: str
    correlation_id: str | None = None
    at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, object] = field(default_factory=dict)


class AuditLog:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> AuditEvent:
        self.events.append(event)
        return event

    def by_correlation(self, correlation_id: str) -> list[AuditEvent]:
        return [e for e in self.events if e.correlation_id == correlation_id]


class Redactor:
    PATTERNS = (re.compile(r"(?i)(access[_-]?key|secret|token|password)\s*[:=]\s*[^,\s]+"), re.compile(r"AKIA[0-9A-Z]{16}"))

    @classmethod
    def text(cls, value: str) -> str:
        result = value
        for pattern in cls.PATTERNS:
            result = pattern.sub("[REDACTED]", result)
        return result


class LoopGuard:
    def __init__(self, max_steps: int = 20, max_cost: float = 1.0) -> None:
        self.max_steps, self.max_cost = max_steps, max_cost
        self.steps, self.cost = 0, 0.0

    def consume(self, cost: float = 0.0) -> bool:
        if self.steps >= self.max_steps or self.cost + cost > self.max_cost:
            return False
        self.steps += 1
        self.cost += cost
        return True


class IsolationGuard:
    """Bloqueia acesso cruzado e restauração com ações externas pendentes."""

    @staticmethod
    def check(operation_id: str, requested_operation_id: str) -> bool:
        return operation_id == requested_operation_id

    @staticmethod
    def restore_allowed(*, external_actions_unknown: bool) -> bool:
        return not external_actions_unknown


class InMemoryBackup:
    """Homologation-only snapshot/restore; it never invokes external actions."""

    def __init__(self) -> None:
        self._snapshots: dict[str, object] = {}

    def backup(self, snapshot_id: str, state: object) -> str:
        self._snapshots[snapshot_id] = deepcopy(state)
        return snapshot_id

    def restore(self, snapshot_id: str, *, external_actions_unknown: bool = False) -> object:
        if external_actions_unknown:
            raise ValueError("restore_blocked_external_state_unknown")
        if snapshot_id not in self._snapshots:
            raise KeyError(snapshot_id)
        return deepcopy(self._snapshots[snapshot_id])

