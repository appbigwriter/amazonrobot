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

    def plan(self, command: Mapping[str, Any], tasks: Iterable[Mapping[str, Any]] | None = None,
             *, memory: Iterable[Mapping[str, Any]] | None = None) -> Plan:
        contextualized = self.receive(command)
        if contextualized["missing_data"]:
            raise ValueError("missing_data:" + ",".join(contextualized["missing_data"]))
        case_id = str(command.get("case_id") or "case-" + contextualized["command_id"])
        memory_items = [dict(item) for item in (memory or ())]
        raw_tasks = list(tasks or self._default_tasks(contextualized["objective"]))
        parsed = [PlanTask(task_id=str(item.get("task_id") or f"task-{index + 1}"),
                           specialty=str(item.get("specialty", "orchestrator")),
                           goal=str(item.get("goal", contextualized["objective"])),
                           completion=str(item.get("completion", "evidence reviewed")),
                           depends_on=tuple(item.get("depends_on", ())),
                           priority=int(item.get("priority", 0)))
                  for index, item in enumerate(raw_tasks)]
        self._validate_dag(parsed)
        detected_conflicts = self._detect_plan_conflicts(contextualized["objective"], parsed, memory_items)
        previous = self.plans.get(case_id)
        plan = Plan(case_id, contextualized["objective"], self._order_tasks(parsed),
                    version=(previous.version + 1 if previous else 1))
        self.plans[case_id] = plan
        self.history.append({
            "event": "planned",
            "case_id": case_id,
            "version": plan.version,
            "memory_consulted": len(memory_items),
            "conflicts_detected": detected_conflicts,
        })
        return plan

    @staticmethod
    def _detect_plan_conflicts(objective: str, tasks: list[PlanTask], memory: list[Mapping[str, Any]]) -> list[dict[str, str]]:
        specialties = {task.specialty for task in tasks}
        conflicts: list[dict[str, str]] = []
        text = objective.lower()
        if "ads" in specialties and ("finance" in specialties or "margem" in text or "margin" in text):
            conflicts.append({"code": "ads_vs_margin", "between": "ads,finance", "resolution": "validar contribuição mínima antes de aumentar gasto"})
        if "ads" in specialties and ("logistics" in specialties or "estoque" in text or "stock" in text):
            conflicts.append({"code": "ads_vs_inventory", "between": "ads,logistics", "resolution": "condicionar tráfego pago à cobertura mínima de estoque"})
        for entry in memory:
            if entry.get("status") == "disputed" or entry.get("conflict"):
                conflicts.append({"code": "prior_memory_conflict", "between": str(entry.get("specialty", "context")), "resolution": str(entry.get("summary", "revisar decisão anterior antes de propor nova ação"))})
        return conflicts

    def synthesize(self, results: Iterable[Mapping[str, Any]], *, plan: Plan | None = None) -> Summary:
        facts: list[str] = []
        hypotheses: list[str] = []
        missing: list[str] = []
        proposals: list[str] = []
        authorizations: list[str] = []
        pending: list[str] = []
        conflicts: list[str] = []
        specialties: set[str] = set()
        ads_proposed = False
        capacity_warning = False
        for result in results:
            specialty = str(result.get("specialty", "")).strip().lower()
            if specialty:
                specialties.add(specialty)
            for finding in result.get("findings", ()):
                text = finding.get("text", "") if isinstance(finding, Mapping) else str(finding)
                classification = finding.get("classification") if isinstance(finding, Mapping) else "confirmed"
                (hypotheses if classification == "hypothesis" else facts).append(str(text))
                if isinstance(finding, Mapping) and (finding.get("conflict") or finding.get("code") == "conflict"):
                    conflicts.append(str(text))
                if specialty == "logistics" and any(word in str(text).lower() for word in ("insuficiente", "insufficient", "capacidade", "stockout", "sem estoque")):
                    capacity_warning = True
            missing.extend(str(item) for item in result.get("missing_data", ()))
            for proposal in result.get("proposals", ()):
                ref = proposal.get("ref", "proposal") if isinstance(proposal, Mapping) else str(proposal)
                proposals.append(str(ref))
                if isinstance(proposal, Mapping) and proposal.get("authorization_required", True):
                    authorizations.append(str(ref))
                if specialty == "ads":
                    ads_proposed = True
            if result.get("status") not in ("completed", None):
                pending.append(str(result.get("status")))
        if ads_proposed and "logistics" in specialties and capacity_warning:
            conflicts.append("ads_vs_logistics_capacity")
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
        low_visibility = any(word in text for word in ("baixa visibilidade", "low visibility", "queda de visitas", "low traffic"))
        if low_visibility:
            # Traffic proposals are only considered after both the account gate
            # and an intelligence baseline have been established.
            tasks.extend([
                {"task_id": "task-2", "specialty": "intelligence", "goal": "establish visibility baseline", "completion": "visibility baseline reviewed", "depends_on": ["task-1"]},
                {"task_id": "task-3", "specialty": "ads", "goal": "assess traffic proposal", "completion": "ads guardrails verified", "depends_on": ["task-1", "task-2"]},
            ])
        if any(word in text for word in ("catalog", "produto", "sku", "asin")):
            tasks.append({"specialty": "catalog", "goal": "check catalog integrity", "completion": "catalog snapshot compared", "depends_on": ["task-1"]})
        if any(word in text for word in ("preço", "margem", "price", "finance", "custo")):
            tasks.append({"specialty": "finance", "goal": "check economics", "completion": "contribution inputs verified", "depends_on": ["task-1"]})
        if any(word in text for word in ("listing", "título", "bullet", "conteúdo", "imagem", "vídeo", "a+")):
            tasks.append({"specialty": "content", "goal": "review listing and media quality", "completion": "listing fields validated", "depends_on": ["task-1"]})
        if any(word in text for word in ("custom", "personaliz")):
            tasks.append({"specialty": "custom", "goal": "assess custom readiness", "completion": "custom constraints checked", "depends_on": ["task-1"]})
        if any(word in text for word in ("logíst", "fba", "fbm", "estoque", "stock")):
            tasks.append({"specialty": "logistics", "goal": "check fulfillment and inventory", "completion": "offer readiness reviewed", "depends_on": ["task-1"]})
        if not low_visibility and any(word in text for word in ("ads", "campanha", "acos", "roas", "tráfego")):
            tasks.append({"specialty": "ads", "goal": "assess ads readiness and stop rules", "completion": "ads guardrails verified", "depends_on": ["task-1"]})
        if any(word in text for word in ("mercado", "concorr", "ranking", "buy box")):
            tasks.append({"specialty": "market", "goal": "evaluate competitive ranking context", "completion": "market baseline checked", "depends_on": ["task-1"]})
        return tasks

    @staticmethod
    def _validate_dag(tasks: list[PlanTask]) -> None:
        seen: set[str] = set()
        for task in tasks:
            if task.task_id in seen:
                raise ValueError("duplicate_task_id:" + task.task_id)
            seen.add(task.task_id)
        keys = seen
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
    def _order_tasks(tasks: list[PlanTask]) -> list[PlanTask]:
        """Return a dependency-safe order, using priority only among ready tasks."""
        by_id = {task.task_id: task for task in tasks}
        remaining = set(by_id)
        completed: set[str] = set()
        ordered: list[PlanTask] = []
        while remaining:
            ready = [by_id[task_id] for task_id in remaining
                     if set(by_id[task_id].depends_on).issubset(completed)]
            if not ready:
                # _validate_dag normally catches this; keep this method safe
                # when called independently in the future.
                raise PlanCycleError("dependency_cycle")
            ready.sort(key=lambda task: (-task.priority, task.task_id))
            selected = ready[0]
            ordered.append(selected)
            remaining.remove(selected.task_id)
            completed.add(selected.task_id)
        return ordered

    @staticmethod
    def _fingerprint(command: Mapping[str, Any]) -> str:
        return hashlib.sha256(repr(sorted((str(k), repr(v)) for k, v in command.items())).encode()).hexdigest()[:16]

