"""Despacho assistido e reconciliação segura (SPEC-07/08)."""

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone

from .contracts import DomainError


@dataclass(frozen=True)
class AutonomyRule:
    rule_id: str
    action_class: str
    scope_ids: frozenset[str]
    min_amount: float = 0.0
    max_amount: float = 0.0
    status: str = "active"
    revision: int = 1


class AutonomyPolicy:
    """Local policy simulator; it never grants external capability."""

    def __init__(self) -> None:
        self.rules: dict[str, AutonomyRule] = {}

    def configure(self, rule: AutonomyRule) -> AutonomyRule:
        self.rules[rule.rule_id] = rule
        return rule

    def simulate(self, rule_id: str, *, action_class: str, scope_id: str, amount: float) -> dict:
        rule = self.rules.get(rule_id)
        if not rule or rule.status != "active" or action_class != rule.action_class or scope_id not in rule.scope_ids or not (rule.min_amount <= amount <= rule.max_amount):
            return {"status": "review", "rule_id": rule_id, "reason": "scope_or_rule_invalid"}
        return {"status": "allowed", "rule_id": rule.rule_id, "revision": rule.revision, "mode": "simulation"}

    def revoke(self, rule_id: str) -> AutonomyRule:
        rule = self.rules[rule_id]
        revoked = replace(rule, status="revoked", revision=rule.revision + 1)
        self.rules[rule_id] = revoked
        return revoked


@dataclass
class Execution:
    id: str
    proposal_id: str
    revision_id: str
    status: str = "prepared"
    sent_at: datetime | None = None
    confirmed_at: datetime | None = None
    external_reference: str | None = None
    mode: str = "assisted"
    idempotency_key: str | None = None
    sent_snapshot: dict | None = None


class BudgetLedger:
    def __init__(self, limit: float, currency: str) -> None:
        self.limit = limit
        self.currency = currency
        self.reserved = 0.0
        self.spent = 0.0

    def reserve(self, amount: float) -> float:
        if amount < 0 or self.reserved + self.spent + amount > self.limit:
            raise DomainError("budget_exceeded", "Reserva excede o limite do envelope.")
        self.reserved += amount
        return self.reserved

    def release(self, amount: float) -> float:
        self.reserved = max(0.0, self.reserved - amount)
        return self.reserved

    def reconcile_unknown(self, amount: float) -> dict:
        """Keep reservation until external spend is known."""
        return {"status": "unknown", "reserved": self.reserved, "amount": amount, "released": False}


class ExecutionService:
    def __init__(self) -> None:
        self.executions: dict[str, Execution] = {}
        self.idempotency: dict[str, str] = {}

    def prepare(self, execution: Execution, approved_revision_id: str, *, current_version: int | None = None, expected_version: int | None = None, snapshot: dict | None = None) -> Execution:
        if execution.revision_id != approved_revision_id:
            raise DomainError("revision_not_approved", "Execução só aceita revisão aprovada.")
        if expected_version is not None and current_version != expected_version:
            raise DomainError("conflict", "Objeto alterado; despacho retido para releitura.")
        execution.sent_snapshot = dict(snapshot or {})
        self.executions[execution.id] = execution
        return execution

    def send_assisted(self, execution_id: str, idempotency_key: str) -> Execution:
        if idempotency_key in self.idempotency:
            return self.executions[self.idempotency[idempotency_key]]
        execution = self.executions[execution_id]
        execution.status = "sent_assisted"
        execution.sent_at = datetime.now(timezone.utc)
        execution.idempotency_key = idempotency_key
        self.idempotency[idempotency_key] = execution_id
        return execution

    def reconcile(self, execution_id: str, *, confirmed: bool, external_reference: str | None = None, partial: bool = False, verification_available: bool = True) -> Execution:
        e = self.executions[execution_id]
        e.status = "confirmed" if confirmed else ("partial" if partial else "unknown")
        e.confirmed_at = datetime.now(timezone.utc) if confirmed else None
        e.external_reference = external_reference
        return e

    def prepare_compensation(self, execution_id: str, *, before: dict, after: dict, spend_consumed: bool, authorized: bool) -> dict:
        if not authorized:
            raise DomainError("compensation_not_authorized", "Compensação exige autorização aplicável.")
        return {"execution_id": execution_id, "before": dict(before), "after": dict(after), "irreversible": spend_consumed, "next_steps": ("reconcile_and_verify" if spend_consumed else "dispatch_assisted",)}

