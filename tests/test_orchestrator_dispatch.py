from app.contracts import ContextScope
from team_amazon.api_service import WorkerPlatform


class QueueBackend:
    def __init__(self):
        self.calls = []

    def enqueue_agent_job(self, context, **kwargs):
        self.calls.append((context, kwargs))
        return {
            "id": f"job-{len(self.calls)}",
            "task_id": kwargs["task_id"],
            "specialty": kwargs["specialty"],
            "status": "queued",
            "version": 1,
        }


def test_orchestrator_plan_tasks_are_materialized_idempotently():
    backend = QueueBackend()
    platform = WorkerPlatform(backend)
    scope = ContextScope("op-1", "acct-1", "mkt-1")
    tasks = [
        {"task_id": "task-1", "specialty": "health", "goal": "check account", "completion": "health reviewed"},
        {"task_id": "task-2", "specialty": "catalog", "goal": "check catalog", "completion": "catalog reviewed", "depends_on": ["task-1"]},
        {"task_id": "task-3", "specialty": "orchestrator", "goal": "do not dispatch"},
    ]

    first = platform.dispatch_orchestrator_tasks(scope, case_id="case-1", command_id="cmd-1", tasks=tasks)
    second = platform.dispatch_orchestrator_tasks(scope, case_id="case-1", command_id="cmd-1", tasks=tasks)

    assert [item["specialty"] for item in first] == ["health", "catalog"]
    assert [item["specialty"] for item in second] == ["health", "catalog"]
    assert len(backend.calls) == 4
    assert backend.calls[0][1]["idempotency_key"] == "orchestrator:cmd-1:task-1"
    assert backend.calls[1][1]["task_id"] == backend.calls[3][1]["task_id"]
    assert backend.calls[1][1]["payload"]["depends_on"] == ["task-1"]

