"""Typed contracts shared by runtime, orchestrator and specialist agents."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal, Mapping, Sequence


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class ContextScope:
    account_id: str
    marketplace_id: str
    operation_id: str | None = None
    product_ids: tuple[str, ...] = ()

    def includes(self, account_id: str, marketplace_id: str, product_id: str | None = None) -> bool:
        return self.account_id == account_id and self.marketplace_id == marketplace_id and (
            product_id is None or not self.product_ids or product_id in self.product_ids
        )

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["product_ids"] = list(self.product_ids)
        return result


@dataclass(frozen=True)
class Limits:
    max_steps: int = 8
    cost_ceiling: float | None = None
    max_repairs: int = 1


@dataclass(frozen=True)
class EvidenceRef:
    ref: str
    source: str
    observed_at: str | None = None
    scope: ContextScope | None = None

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["scope"] = self.scope.to_dict() if self.scope else None
        return value


@dataclass(frozen=True)
class Finding:
    code: str
    text: str
    classification: Literal["confirmed", "hypothesis", "unavailable"] = "confirmed"
    severity: Literal["critical", "high", "normal", "low"] = "normal"
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class Proposal:
    ref: str
    action: str
    changes: tuple[Mapping[str, Any], ...] = ()
    authorization_required: bool = True
    verification: str | None = None


@dataclass
class AgentResult:
    status: Literal["completed", "waiting_data", "blocked", "failed"]
    findings: list[Finding] = field(default_factory=list)
    evidence_refs: list[EvidenceRef] = field(default_factory=list)
    proposals: list[Proposal] = field(default_factory=list)
    missing_data: list[str] = field(default_factory=list)
    usage: dict[str, Any] = field(default_factory=dict)
    errors: list[dict[str, str]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "findings": [asdict(item) for item in self.findings],
            "evidence_refs": [item.to_dict() for item in self.evidence_refs],
            "proposals": [asdict(item) for item in self.proposals],
            "missing_data": list(self.missing_data),
            "usage": dict(self.usage),
            "errors": list(self.errors),
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True)
class ToolSpec:
    name: str
    mode: Literal["read", "prepare", "action"] = "read"
    allowed_specialties: tuple[str, ...] = ()
    required_fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class ToolCall:
    name: str
    args: Mapping[str, Any]
    run_id: str
    mode: Literal["read", "prepare", "action"]


@dataclass(frozen=True)
class AgentSpec:
    specialty: str
    version: str
    output_fields: tuple[str, ...]
    tool_names: tuple[str, ...] = ()
    policy: Mapping[str, Any] = field(default_factory=dict)


@dataclass
class AgentRun:
    run_id: str
    task_id: str
    agent: AgentSpec
    scope: ContextScope
    limits: Limits
    status: str = "scheduled"
    steps: int = 0
    cost: float = 0.0
    paused: bool = False
    audit: list[dict[str, Any]] = field(default_factory=list)
    result: AgentResult | None = None


@dataclass(frozen=True)
class PlanTask:
    task_id: str
    specialty: str
    goal: str
    completion: str
    depends_on: tuple[str, ...] = ()
    priority: int = 0


@dataclass
class Plan:
    case_id: str
    objective: str
    tasks: list[PlanTask]
    version: int = 1
    status: str = "planned"

    def to_dict(self) -> dict[str, Any]:
        return {"case_id": self.case_id, "objective": self.objective,
                "tasks": [asdict(task) for task in self.tasks],
                "version": self.version, "status": self.status}


@dataclass(frozen=True)
class Summary:
    facts: tuple[str, ...] = ()
    hypotheses: tuple[str, ...] = ()
    missing_data: tuple[str, ...] = ()
    proposals: tuple[str, ...] = ()
    authorizations: tuple[str, ...] = ()
    pending_verifications: tuple[str, ...] = ()
    next_action: str = ""
    conflicts: tuple[str, ...] = ()


def ensure_scope(payload: Mapping[str, Any]) -> ContextScope:
    """Build a scope while rejecting absent identity fields."""
    scope = payload.get("scope") or payload.get("context") or {}
    missing = [key for key in ("account_id", "marketplace_id") if not scope.get(key)]
    if missing:
        raise ValueError("missing_scope:" + ",".join(missing))
    return ContextScope(
        account_id=str(scope["account_id"]), marketplace_id=str(scope["marketplace_id"]),
        operation_id=scope.get("operation_id"), product_ids=tuple(scope.get("product_ids", ())),
    )


def serializable(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, (list, tuple)):
        return [serializable(item) for item in value]
    if isinstance(value, Mapping):
        return {key: serializable(item) for key, item in value.items()}
    return value

