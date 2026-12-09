"""Assistive orchestration: triage, dependency planning and evidence synthesis."""

from __future__ import annotations

import hashlib
from dataclasses import asdict
from typing import Any, Iterable, Mapping

from app.contracts import Plan, PlanTask, Summary


class PlanCycleError(ValueError):
    """Raised when a task graph contains a dependency cycle."""


class Orchestrator:
    """In-memory orchestration service with idempotent command handling."""

    def __init__(self) -> None:
        self.commands: dict[str, dict[str, Any]] = {}
        self.plans: dict[str, Plan] = {}
        self.history: list[dict[str, Any]] = []

    def receive(self, command: Mapping[str, Any]) -> dict[str, Any]:
        command_id = str(command.get("command_id") or self._fingerprint(command))
        if command_id in self.commands:
            return {**self.commands[command_id], "deduplicated": True}
        context = command.get("context") or {}
        objective = str(command.get("objective") or command.get("text") or "").strip()
        intent = str(command.get("intent") or self._classify(objective))
        missing = []
        if intent in {"diagnose", "prepare"} and not context.get("account_id"):
            missing.append("account_id")
        if intent in {"diagnose", "prepare"} and not context.get("marketplace_id"):
            missing.append("marketplace_id")
        if intent == "diagnose" and not context.get("product_id") and not context.get("product_ids") and not command.get("memory"):
            missing.append("product_id")
        if not objective:
            missing.append("objective")
        result = {"command_id": command_id, "intent": intent, "objective": objective,
                  "context": dict(context), "missing_data": missing,
                  "status": "waiting_data" if missing else "contextualized", "deduplicated": False}
        self.commands[command_id] = result
        self.history.append({"event": "received", "command_id": command_id, "intent": intent})
        return result

    def plan(self, command: Mapping[str, Any], tasks: Iterable[Mapping[str, Any]] | None = None) -> Plan:
        contextualized = self.receive(command)
        if contextualized["missing_data"]:
            raise ValueError("missing_data:" + ",".join(contextualized["missing_data"]))
        case_id = str(command.get("case_id") or "case-" + contextualized["command_id"])
        raw_tasks = list(tasks or self._default_tasks(contextualized["objective"]))
        parsed = [PlanTask(task_id=str(item.get("task_id") or f"task-{index + 1}"),
                           specialty=str(item.get("specialty", "orchestrator")),
                           goal=str(item.get("goal", contextualized["objective"])),
                           completion=str(item.get("completion", "evidence reviewed")),
                           depends_on=tuple(item.get("depends_on", ())),
                           priority=int(item.get("priority", 0)))
                  for index, item in enumerate(raw_tasks)]
        self._validate_dag(parsed)
        plan = Plan(case_id, contextualized["objective"], sorted(parsed, key=lambda item: (-item.priority, item.task_id)))
        self.plans[case_id] = plan
        self.history.append({"event": "planned", "case_id": case_id, "version": plan.version})
        return plan

    def synthesize(self, results: Iterable[Mapping[str, Any]], *, plan: Plan | None = None) -> Summary:
        facts: list[str] = []
        hypotheses: list[str] = []
        missing: list[str] = []
        proposals: list[str] = []
        authorizations: list[str] = []
        pending: list[str] = []
        conflicts: list[str] = []
        for result in results:
            for finding in result.get("findings", ()):
                text = finding.get("text", "") if isinstance(finding, Mapping) else str(finding)
                classification = finding.get("classification") if isinstance(finding, Mapping) else "confirmed"
                (hypotheses if classification == "hypothesis" else facts).append(str(text))
                if isinstance(finding, Mapping) and (finding.get("conflict") or finding.get("code") == "conflict"):
                    conflicts.append(str(text))
            missing.extend(str(item) for item in result.get("missing_data", ()))
            for proposal in result.get("proposals", ()):
                ref = proposal.get("ref", "proposal") if isinstance(proposal, Mapping) else str(proposal)
                proposals.append(str(ref))
                if isinstance(proposal, Mapping) and proposal.get("authorization_required", True):
                    authorizations.append(str(ref))
            if result.get("status") not in ("completed", None):
                pending.append(str(result.get("status")))
        # Keep stable order and avoid duplicate prompts/facts.
        unique = lambda values: tuple(dict.fromkeys(values))
        next_action = "resolve specialist conflicts" if conflicts else ("request missing data" if missing else ("review proposals and authorize explicitly" if proposals else "verify evidence"))
        return Summary(unique(facts), unique(hypotheses), unique(missing), unique(proposals),
                       unique(authorizations), unique(pending), next_action, unique(conflicts))

    def close(self, case_id: str, *, verified: bool, unknown_outcome: bool = False) -> dict[str, Any]:
        plan = self.plans.get(case_id)
        if not plan:
            raise KeyError(case_id)
        if unknown_outcome or not verified:
            plan.status = "awaiting_verification"
            reason = "result_unknown" if unknown_outcome else "verification_pending"
        else:
            plan.status = "completed"
            reason = "verified"
        self.history.append({"event": "closed", "case_id": case_id, "status": plan.status, "reason": reason})
        return {"case_id": case_id, "status": plan.status, "reason": reason, "next_action": "reconcile" if unknown_outcome else None}

    @staticmethod
    def _classify(objective: str) -> str:
        text = objective.lower()
        if any(word in text for word in ("pause", "parar", "interromper")):
            return "pause"
        if any(word in text for word in ("como", "explique", "por quê", "why")):
            return "explain"
        if any(word in text for word in ("prepar", "criar", "campanha", "listing")):
            return "prepare"
        return "diagnose"

    @staticmethod
    def _default_tasks(objective: str) -> list[dict[str, Any]]:
        text = objective.lower()
        tasks: list[dict[str, Any]] = [{"specialty": "health", "goal": "check account aptitude", "completion": "health evidence reviewed"}]
        if any(word in text for word in ("catalog", "produto", "sku", "asin")):
            tasks.append({"specialty": "catalog", "goal": "check catalog integrity", "completion": "catalog snapshot compared", "depends_on": ["task-1"]})
        if any(word in text for word in ("preço", "margem", "price", "finance")):
            tasks.append({"specialty": "finance", "goal": "check economics", "completion": "contribution inputs verified", "depends_on": ["task-1"]})
        return tasks

    @staticmethod
    def _validate_dag(tasks: list[PlanTask]) -> None:
        keys = {task.task_id for task in tasks}
        for task in tasks:
            unknown = set(task.depends_on) - keys
            if unknown:
                raise ValueError("unknown_dependency:" + ",".join(sorted(unknown)))
        visiting: set[str] = set(); visited: set[str] = set()
        graph = {task.task_id: task.depends_on for task in tasks}

        def visit(node: str) -> None:
            if node in visiting:
                raise PlanCycleError("dependency_cycle:" + node)
            if node in visited:
                return
            visiting.add(node)
            for dep in graph[node]:
                visit(dep)
            visiting.remove(node); visited.add(node)
        for node in graph:
            visit(node)

    @staticmethod
    def _fingerprint(command: Mapping[str, Any]) -> str:
        return hashlib.sha256(repr(sorted((str(k), repr(v)) for k, v in command.items())).encode()).hexdigest()[:16]

