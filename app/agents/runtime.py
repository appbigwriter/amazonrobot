"""Safe local runtime for agents and registered tools.

This module intentionally has no network, shell or Amazon SDK integration. A
tool is just a callable supplied by the host and every call is audited before
the callable is reached.
"""

from __future__ import annotations

import json
import uuid
from copy import deepcopy
from dataclasses import asdict
from typing import Any, Callable, Mapping

from app.contracts import AgentResult, AgentRun, AgentSpec, ContextScope, Limits, ToolCall, ToolSpec


class RuntimeErrorBase(Exception):
    code = "runtime_error"


class ContractError(RuntimeErrorBase):
    code = "invalid_contract"


class AccessDenied(RuntimeErrorBase):
    code = "access_denied"


class LimitExceeded(RuntimeErrorBase):
    code = "limit_exceeded"


class OutputValidationError(RuntimeErrorBase):
    code = "invalid_output"


class LoopGuard:
    """Per-run step/cost guard used by the executor, not just a policy object."""

    def __init__(self, max_steps: int, max_cost: float | None = None) -> None:
        self.max_steps = max(0, int(max_steps))
        self.max_cost = float("inf") if max_cost is None else max(0.0, float(max_cost))
        self.steps = 0
        self.cost = 0.0

    def consume(self, cost: float = 0.0) -> bool:
        requested = float(cost)
        if requested < 0:
            raise ValueError("cost_must_be_non_negative")
        # A zero-cost reservation is still work: when the ceiling is already
        # reached (including a zero ceiling), no further callback may start.
        if (self.steps >= self.max_steps or self.cost >= self.max_cost
                or self.cost + requested > self.max_cost):
            return False
        self.steps += 1
        self.cost += requested
        return True


class AgentRegistry:
    """Version-pinned registry. Registration rejects incomplete contracts."""

    def __init__(self) -> None:
        self._specs: dict[tuple[str, str], AgentSpec] = {}

    def register(self, spec: AgentSpec) -> AgentSpec:
        if not spec.specialty or not spec.version:
            raise ContractError("specialty_and_version_required")
        if not spec.output_fields:
            raise ContractError("output_schema_required")
        key = (spec.specialty, spec.version)
        if key in self._specs:
            raise ContractError("agent_version_already_registered")
        # Keep a private snapshot: a caller must not be able to rewrite an
        # activated version through a mutable policy mapping.
        stored = deepcopy(spec)
        self._specs[key] = stored
        return deepcopy(stored)

    def resolve(self, specialty: str, version: str | None = None) -> AgentSpec:
        if version:
            try:
                return deepcopy(self._specs[(specialty, version)])
            except KeyError as exc:
                raise ContractError("agent_version_not_found") from exc
        matches = [spec for (name, _), spec in self._specs.items() if name == specialty]
        if not matches:
            raise ContractError("agent_not_found")
        return deepcopy(sorted(matches, key=lambda item: item.version)[-1])

    def snapshot(self) -> list[dict[str, Any]]:
        return [asdict(deepcopy(item)) for item in self._specs.values()]

    @staticmethod
    def validate_result(spec: AgentSpec, result: AgentResult) -> None:
        if not isinstance(result, AgentResult):
            raise OutputValidationError("result_must_be_agent_result")
        serialized = result.to_dict()
        missing = [field for field in spec.output_fields if field not in serialized]
        if missing:
            raise OutputValidationError("missing_output_fields:" + ",".join(missing))
        if result.status not in {"completed", "waiting_data", "blocked", "failed"}:
            raise OutputValidationError("invalid_status")


class ToolGateway:
    """Allowlist and scope gate for deterministic, registered tool calls."""

    def __init__(self) -> None:
        self._tools: dict[str, tuple[ToolSpec, Callable[..., Any]]] = {}
        self.audit: list[dict[str, Any]] = []

    def register(self, spec: ToolSpec, handler: Callable[..., Any]) -> None:
        if spec.name in self._tools:
            raise ContractError("tool_already_registered")
        self._tools[spec.name] = (spec, handler)

    def call(self, call: ToolCall, *, specialty: str, scope: ContextScope,
             authorized: bool = False) -> Any:
        entry = self._tools.get(call.name)
        if not entry:
            self._record(call, "denied", "tool_not_registered")
            raise AccessDenied("tool_not_registered")
        spec, handler = entry
        if spec.allowed_specialties and specialty not in spec.allowed_specialties:
            self._record(call, "denied", "specialty_not_allowed")
            raise AccessDenied("specialty_not_allowed")
        missing = [field for field in spec.required_fields if field not in call.args]
        if missing:
            self._record(call, "denied", "missing_fields:" + ",".join(missing))
            raise ContractError("missing_tool_fields")
        if call.mode != spec.mode:
            self._record(call, "denied", "tool_mode_mismatch")
            raise AccessDenied("tool_mode_mismatch")
        if call.mode == "action" and not authorized:
            self._record(call, "denied", "authorization_required")
            raise AccessDenied("authorization_required")
        try:
            self._check_scope(call.args, scope)
        except AccessDenied as exc:
            self._record(call, "denied", str(exc))
            raise
        self._record(call, "allowed", None)
        # Handlers receive immutable-ish data only; no credentials are exposed.
        return handler(**dict(call.args))

    def _check_scope(self, args: Mapping[str, Any], scope: ContextScope) -> None:
        if args.get("operation_id") and scope.operation_id and args["operation_id"] != scope.operation_id:
            raise AccessDenied("operation_scope_mismatch")
        if args.get("account_id") and args["account_id"] != scope.account_id:
            raise AccessDenied("account_scope_mismatch")
        if args.get("marketplace_id") and args["marketplace_id"] != scope.marketplace_id:
            raise AccessDenied("marketplace_scope_mismatch")
        if args.get("product_id") and not scope.includes(scope.account_id, scope.marketplace_id, args["product_id"]):
            raise AccessDenied("product_scope_mismatch")

    def _record(self, call: ToolCall, status: str, reason: str | None) -> None:
        self.audit.append({"run_id": call.run_id, "tool": call.name,
                           "mode": call.mode, "status": status, "reason": reason})


class SessionExecutor:
    """Execute a local agent callback under step/cost/pause controls."""

    def __init__(self, registry: AgentRegistry, gateway: ToolGateway | None = None) -> None:
        self.registry = registry
        self.gateway = gateway or ToolGateway()
        self.runs: dict[str, AgentRun] = {}
        self.loop_guards: dict[str, LoopGuard] = {}

    def start(self, task_id: str, specialty: str, scope: ContextScope,
              *, version: str | None = None, limits: Limits | None = None) -> AgentRun:
        spec = self.registry.resolve(specialty, version)
        run = AgentRun(str(uuid.uuid4()), task_id, spec, scope, limits or Limits(), status="validating_context")
        self.runs[run.run_id] = run
        self.loop_guards[run.run_id] = LoopGuard(run.limits.max_steps, run.limits.cost_ceiling)
        return run

    def pause(self, run_id: str, reason: str = "requested") -> AgentRun:
        run = self._get(run_id)
        run.paused = True
        run.status = "paused"
        run.audit.append({"event": "paused", "reason": reason})
        return run

    def resume(self, run_id: str) -> AgentRun:
        run = self._get(run_id)
        run.paused = False
        run.status = "executing"
        run.audit.append({"event": "resumed"})
        return run

    def execute(self, run_id: str, callback: Callable[[AgentRun], AgentResult]) -> AgentResult:
        run = self._get(run_id)
        if run.paused:
            return self._limit_result(run, "paused", set_run_status=False)
        guard = self.loop_guards[run_id]
        if not guard.consume():
            return self._limit_result(run, "max_steps" if guard.steps >= guard.max_steps else "cost_ceiling")
        run.status = "executing"
        run.steps = guard.steps
        result: AgentResult | None = None
        try:
            result = callback(run)
            self.registry.validate_result(run.agent, result)
            # Keep the guard and public counters in lockstep when usage is
            # discovered by the callback after useful work was produced.
            guard.cost = run.cost = max(0.0, float(run.cost))
            if (run.limits.cost_ceiling is not None
                    and run.cost > run.limits.cost_ceiling):
                return self._limit_result(run, "cost_ceiling", partial=result)
            run.result = result
            run.status = "paused" if run.paused else result.status
            result.usage["steps"] = run.steps
            result.usage["cost"] = run.cost
            return result
        except RuntimeErrorBase as exc:
            result = AgentResult("failed", errors=[{"code": exc.code, "message": str(exc)}])
            run.result, run.status = result, "failed"
            return result
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            result = AgentResult("failed", errors=[{"code": "invalid_output", "message": str(exc)}])
            run.result, run.status = result, "failed"
            return result

    def _limit_result(self, run: AgentRun, reason: str, *,
                      partial: AgentResult | None = None,
                      set_run_status: bool = True) -> AgentResult:
        # Never erase useful work when a subsequent iteration is denied.
        result = partial if partial is not None else deepcopy(run.result or AgentResult("blocked"))
        result.status = "blocked"
        result.errors.append({"code": "limit_exceeded" if reason != "paused" else "paused",
                              "message": reason if reason != "paused" else "run_is_paused"})
        result.usage["steps"] = run.steps
        result.usage["cost"] = run.cost
        run.result = result
        if set_run_status:
            run.status = "blocked"
        run.audit.append({"event": "limit", "reason": reason})
        return result

    def _get(self, run_id: str) -> AgentRun:
        try:
            return self.runs[run_id]
        except KeyError as exc:
            raise ContractError("run_not_found") from exc

