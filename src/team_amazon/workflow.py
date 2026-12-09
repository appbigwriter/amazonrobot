"""Casos, tarefas e transições verificáveis (SPEC-06)."""

from dataclasses import dataclass, field, replace

from .contracts import ConflictError, DomainError


@dataclass(frozen=True)
class Case:
    id: str
    operation_id: str
    report: str
    hypothesis: str
    status: str = "detected"
    verified: bool = False


@dataclass(frozen=True)
class Task:
    id: str
    case_id: str
    title: str
    assignee: str
    criterion: str
    priority: int = 0
    status: str = "todo"
    depends_on: tuple[str, ...] = ()


class Workflow:
    ALLOWED = {
        "detected": {"investigating", "waiting_information"},
        "investigating": {"prepared", "blocked"},
        "prepared": {"awaiting_approval", "executing"},
        "awaiting_approval": {"executing", "blocked"},
        "executing": {"verification", "execution_failed"},
        "verification": {"completed", "investigating"},
        "waiting_information": {"investigating", "blocked"},
        "blocked": {"investigating", "cancelled"},
        "execution_failed": {"investigating", "cancelled"},
    }

    def __init__(self) -> None:
        self.cases: dict[str, Case] = {}
        self.tasks: dict[str, Task] = {}
        self.recurring_fingerprints: set[str] = set()

    def open_case(self, case: Case) -> Case:
        if not case.operation_id or not case.report or not case.hypothesis:
            raise DomainError("case_context_required", "Caso exige contexto, relato e hipótese.")
        self.cases[case.id] = case
        return case

    def add_task(self, task: Task) -> Task:
        if task.case_id not in self.cases or not task.assignee or not task.criterion:
            raise DomainError("task_invalid", "Tarefa exige caso, responsável e critério.")
        proposed = {task.id: set(task.depends_on)} | {t.id: set(t.depends_on) for t in self.tasks.values()}
        if self._cyclic(proposed):
            raise DomainError("dependency_cycle", "Dependência circular não permitida.")
        self.tasks[task.id] = task
        return task

    def prioritize(self, task_id: str, *, impact: float, urgency: float, confidence: float, cost: float, effort: float) -> Task:
        """Score configurável, sem ultrapassar pré-condições do grafo."""
        task = self.tasks[task_id]
        score = round(impact * 3 + urgency * 2 + confidence - cost - effort, 4)
        updated = replace(task, priority=int(score * 100))
        self.tasks[task_id] = updated
        return updated

    def add_recurring(self, task: Task, fingerprint: str) -> Task:
        if fingerprint in self.recurring_fingerprints:
            existing = next((candidate for candidate in self.tasks.values() if candidate.title == task.title and candidate.case_id == task.case_id), None)
            if existing:
                return existing
        self.recurring_fingerprints.add(fingerprint)
        return self.add_task(task)

    def transition_case(self, case_id: str, status: str, *, evidence: bool = False) -> Case:
        case = self.cases[case_id]
        if status not in self.ALLOWED.get(case.status, set()):
            raise DomainError("invalid_transition", f"Transição {case.status}->{status} não permitida.")
        if status == "completed" and not evidence:
            raise DomainError("verification_required", "Conclusão exige evidência ou justificativa.")
        updated = replace(case, status=status, verified=evidence or case.verified)
        self.cases[case_id] = updated
        return updated

    def _cyclic(self, graph: dict[str, set[str]]) -> bool:
        visiting, visited = set(), set()
        def visit(node: str) -> bool:
            if node in visiting:
                return True
            if node in visited:
                return False
            visiting.add(node)
            if any(dep in graph and visit(dep) for dep in graph[node]):
                return True
            visiting.remove(node)
            visited.add(node)
            return False
        return any(visit(n) for n in graph)

