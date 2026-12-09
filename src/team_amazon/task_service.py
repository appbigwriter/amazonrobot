"""Task transitions backed by the context-bound PostgreSQL repository."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from .contracts import ConflictError, DomainError


class TaskService:
    """Enforce workflow invariants before delegating the versioned update."""

    _TRANSITIONS = {
        "todo": {"in_progress", "blocked"},
        "in_progress": {"waiting_information", "blocked", "completed"},
        "blocked": {"in_progress"},
        "waiting_information": {"in_progress"},
        "completed": set(),
    }

    def __init__(self, repository: Any) -> None:
        self.repository = repository

    def transition(self, context: Any, task_id: str, status: str, expected_version: int, evidence_ids: Sequence[str] = ()) -> dict[str, Any]:
        task = self._task(context, task_id)
        allowed = self._TRANSITIONS.get(str(task.get("status")), set())
        if status not in allowed:
            raise DomainError("invalid_transition", f"Transição {task.get('status')}->{status} não permitida.")
        if status == "in_progress":
            self._require_completed_dependencies(context, task)
        if status == "completed":
            self._require_active_evidence(context, task, evidence_ids)
        # expected_version is passed through to the repository: no optimistic
        # success or client-side overwrite is possible.
        return self.repository.update_task(context, task_id, expected_version=expected_version, status=status)

    def _task(self, context: Any, task_id: str) -> dict[str, Any]:
        for task in self.repository.list_tasks(context):
            if str(task.get("id")) == str(task_id):
                return task
        raise DomainError("task_not_found", "Tarefa não encontrada no contexto autorizado.")

    def _require_completed_dependencies(self, context: Any, task: Mapping[str, Any]) -> None:
        dependency_ids = [str(value) for value in (task.get("depends_on") or ())]
        if not dependency_ids:
            return
        by_id = {str(item.get("id")): item for item in self.repository.list_tasks(context, case_id=task.get("case_id"))}
        missing = [dependency for dependency in dependency_ids if dependency not in by_id]
        if missing:
            raise DomainError("dependency_not_found", "Dependência da tarefa não está disponível no contexto.")
        pending = [dependency for dependency in dependency_ids if by_id[dependency].get("status") != "completed"]
        if pending:
            raise DomainError("dependencies_pending", "Todas as dependências precisam estar concluídas.")

    def _require_active_evidence(self, context: Any, task: Mapping[str, Any], evidence_ids: Sequence[str]) -> None:
        ids = {str(value) for value in evidence_ids}
        if not ids:
            raise DomainError("completion_evidence_required", "Conclusão exige evidência persistida.")
        evidence = {str(item.get("id")): item for item in self.repository.list_evidences(context)}
        case_id = str(task.get("case_id"))
        for evidence_id in ids:
            item = evidence.get(evidence_id)
            metadata = item.get("metadata") if item else None
            if (not item or item.get("status") != "active" or item.get("source_type") != "manual:verification" or
                    not isinstance(metadata, Mapping) or str(metadata.get("case_id")) != case_id or
                    metadata.get("verification_result") != "passed" or not str(metadata.get("verified_by", "")).strip()):
                raise DomainError("completion_evidence_invalid", "Evidência ativa vinculada ao caso da tarefa é obrigatória.")


__all__ = ["TaskService"]

