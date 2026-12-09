"""Auditoria, saneamento de segredos e limites de IA (SPEC-10)."""

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from copy import deepcopy
from typing import Any, Mapping


class SecurityContractError(ValueError):
    """Stable local contract error; no provider or secret details are exposed."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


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
        safe = replace(event, metadata=Redactor.value(event.metadata))
        self.events.append(safe)
        return safe

    def by_correlation(self, correlation_id: str) -> list[AuditEvent]:
        return [e for e in self.events if e.correlation_id == correlation_id]


class Redactor:
    PATTERNS = (
        re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]+"),
        re.compile(r"(?i)(access[_-]?key|secret|token|password|authorization|cookie)\s*[:=]\s*[^,\s]+"),
        re.compile(r"AKIA[0-9A-Z]{16}"),
    )

    @classmethod
    def text(cls, value: str) -> str:
        result = value
        for pattern in cls.PATTERNS:
            result = pattern.sub("[REDACTED]", result)
        return result

    @classmethod
    def value(cls, value: Any) -> Any:
        """Redact nested log/export values, including secret-looking keys."""
        if isinstance(value, str):
            return cls.text(value)
        if isinstance(value, Mapping):
            safe: dict[Any, Any] = {}
            for key, item in value.items():
                key_text = str(key)
                if re.search(r"(?i)(secret|token|password|authorization|cookie|access[_-]?key)", key_text):
                    safe[key] = "[REDACTED]"
                else:
                    safe[key] = cls.value(item)
            return safe
        if isinstance(value, list):
            return [cls.value(item) for item in value]
        if isinstance(value, tuple):
            return tuple(cls.value(item) for item in value)
        return value


@dataclass(frozen=True)
class UsageEvent:
    """Auditable usage without open credentials or Ads-budget substitution."""

    task_id: str
    agent_id: str
    units: Decimal
    currency: str
    cost: Decimal | None
    cost_status: str
    period: str

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise SecurityContractError("usage_task_required")
        if not isinstance(self.agent_id, str) or not self.agent_id.strip():
            raise SecurityContractError("usage_agent_required")
        units = _non_negative_decimal(self.units, "usage_units")
        if not isinstance(self.currency, str) or not re.fullmatch(r"[A-Z]{3}", self.currency):
            raise SecurityContractError("usage_currency_invalid")
        if self.cost_status not in {"known", "estimated", "unknown"}:
            raise SecurityContractError("usage_cost_status_invalid")
        cost = None if self.cost is None else _non_negative_decimal(self.cost, "usage_cost")
        if self.cost_status == "unknown" and cost is not None:
            raise SecurityContractError("usage_unknown_cost_value")
        if self.cost_status in {"known", "estimated"} and cost is None:
            raise SecurityContractError("usage_cost_required")
        if not isinstance(self.period, str) or not self.period.strip():
            raise SecurityContractError("usage_period_required")
        object.__setattr__(self, "units", units)
        object.__setattr__(self, "cost", cost)


def _non_negative_decimal(value: Any, code: str) -> Decimal:
    if isinstance(value, bool):
        raise SecurityContractError(code)
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise SecurityContractError(code) from None
    if not number.is_finite() or number < 0:
        raise SecurityContractError(code)
    return number


class UsageLedger:
    """Small in-process usage ledger with an independent AI cost ceiling."""

    def __init__(self, *, max_cost: Decimal | int | str | None = None,
                 currency: str | None = None, max_events: int = 10_000):
        self.max_cost = None if max_cost is None else _non_negative_decimal(max_cost, "usage_limit_invalid")
        if currency is not None and (not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency)):
            raise SecurityContractError("usage_currency_invalid")
        if isinstance(max_events, bool) or not isinstance(max_events, int) or max_events < 1:
            raise SecurityContractError("usage_event_limit_invalid")
        self.currency = currency
        self.max_events = max_events
        self.events: list[UsageEvent] = []

    def record(self, event: UsageEvent) -> UsageEvent:
        if len(self.events) >= self.max_events:
            raise SecurityContractError("usage_event_limit_reached")
        if self.currency is not None and event.currency != self.currency:
            raise SecurityContractError("usage_incompatible_currency")
        if self.max_cost is not None and event.cost is not None:
            if self.currency is None:
                self.currency = event.currency
            current = sum((item.cost for item in self.events
                           if item.cost is not None and item.currency == self.currency), Decimal("0"))
            if current + event.cost > self.max_cost:
                raise SecurityContractError("cost_limit_reached")
        self.events.append(event)
        return event

    def total_cost(self, currency: str | None = None) -> Decimal | None:
        selected = currency or self.currency
        if selected is None:
            currencies = {item.currency for item in self.events if item.cost is not None}
            if len(currencies) > 1:
                raise SecurityContractError("usage_incompatible_currency")
        costs = [item.cost for item in self.events
                 if item.cost is not None and (selected is None or item.currency == selected)]
        return sum(costs, Decimal("0")) if costs else None


@dataclass(frozen=True)
class HealthStatus:
    """Separate component health; missing observations never become healthy."""

    application: str = "unknown"
    queue: str = "unknown"
    storage: str = "unknown"
    connectors: Mapping[str, str] = field(default_factory=dict)

    VALID = frozenset({"healthy", "degraded", "unavailable", "unknown"})

    def __post_init__(self) -> None:
        if not isinstance(self.connectors, Mapping):
            raise SecurityContractError("health_connector_invalid")
        statuses = (self.application, self.queue, self.storage, *self.connectors.values())
        if any(status not in self.VALID for status in statuses):
            raise SecurityContractError("health_status_invalid")
        if any(not isinstance(name, str) or not name.strip() for name in self.connectors):
            raise SecurityContractError("health_connector_invalid")

    @property
    def overall(self) -> str:
        statuses = (self.application, self.queue, self.storage, *self.connectors.values())
        if "unavailable" in statuses:
            return "unavailable"
        if "unknown" in statuses:
            return "unknown"
        if "degraded" in statuses:
            return "degraded"
        return "healthy"

    def as_dict(self) -> dict[str, Any]:
        return {
            "application": self.application,
            "queue": self.queue,
            "storage": self.storage,
            "connectors": dict(self.connectors),
            "overall": self.overall,
        }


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

