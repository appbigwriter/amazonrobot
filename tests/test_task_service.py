import pytest

from team_amazon.contracts import ConflictError, DomainError
from team_amazon.task_service import TaskService


class FakeRepository:
    def __init__(self):
        self.tasks = [
            {"id": "t1", "case_id": "c1", "status": "todo", "version": 1, "depends_on": ("t0",)},
            {"id": "t0", "case_id": "c1", "status": "in_progress", "version": 1, "depends_on": ()},
        ]
        self.evidences = [
            {"id": "e1", "status": "active", "source_type": "manual:verification", "metadata": {"case_id": "c1", "verification_result": "passed", "verified_by": "reviewer-1"}},
            {"id": "e2", "status": "archived", "source_type": "manual:verification", "metadata": {"case_id": "c1", "verification_result": "passed", "verified_by": "reviewer-1"}},
            {"id": "e3", "status": "active", "source_type": "diagnostic", "metadata": {"case_id": "c1", "verification_result": "passed", "verified_by": "reviewer-1"}},
            {"id": "e4", "status": "active", "source_type": "manual:verification", "metadata": {"case_id": "other", "verification_result": "passed", "verified_by": "reviewer-1"}},
            {"id": "e5", "status": "active", "source_type": "manual:verification", "metadata": {"case_id": "c1", "verification_result": "failed", "verified_by": "reviewer-1"}},
        ]

    def list_tasks(self, context, case_id=None):
        return [task for task in self.tasks if case_id is None or task["case_id"] == case_id]

    def list_evidences(self, context):
        return list(self.evidences)

    def update_task(self, context, task_id, *, expected_version, status):
        task = next(task for task in self.tasks if task["id"] == task_id)
        if expected_version != task["version"]:
            raise ConflictError()
        task["status"] = status
        task["version"] += 1
        return dict(task)


def test_transition_requires_completed_dependencies():
    repository = FakeRepository()
    service = TaskService(repository)
    with pytest.raises(DomainError, match="dependências"):
        service.transition({}, "t1", "in_progress", 1)
    repository.tasks[1]["status"] = "completed"
    assert service.transition({}, "t1", "in_progress", 1)["status"] == "in_progress"


def test_completed_requires_persisted_active_case_evidence():
    repository = FakeRepository()
    repository.tasks[1]["status"] = "completed"
    repository.tasks[0]["status"] = "in_progress"
    service = TaskService(repository)
    with pytest.raises(DomainError, match="evidência"):
        service.transition({}, "t1", "completed", 1, evidence_ids=[])
    with pytest.raises(DomainError, match="Evidência"):
        service.transition({}, "t1", "completed", 1, evidence_ids=["e2"])
    with pytest.raises(DomainError, match="Evidência"):
        service.transition({}, "t1", "completed", 1, evidence_ids=["e3"])
    with pytest.raises(DomainError, match="Evidência"):
        service.transition({}, "t1", "completed", 1, evidence_ids=["e4"])
    with pytest.raises(DomainError, match="Evidência"):
        service.transition({}, "t1", "completed", 1, evidence_ids=["e5"])
    assert service.transition({}, "t1", "completed", 1, evidence_ids=["e1"])["status"] == "completed"


def test_invalid_transition_and_stale_version_are_not_client_overridable():
    repository = FakeRepository()
    service = TaskService(repository)
    with pytest.raises(DomainError, match="Transição"):
        service.transition({}, "t1", "completed", 1)
    repository.tasks[1]["status"] = "completed"
    with pytest.raises(ConflictError):
        service.transition({}, "t1", "in_progress", 99)


def test_task_not_found_is_context_safe():
    service = TaskService(FakeRepository())
    with pytest.raises(DomainError, match="contexto autorizado"):
        service.transition({}, "other-task", "in_progress", 1)


@pytest.mark.parametrize("previous", ["blocked", "waiting_information"])
def test_blocked_or_waiting_task_can_resume_only_through_in_progress(previous):
    repository = FakeRepository()
    repository.tasks[0]["status"] = previous
    repository.tasks[1]["status"] = "completed"
    service = TaskService(repository)
    assert service.transition({}, "t1", "in_progress", 1)["status"] == "in_progress"

