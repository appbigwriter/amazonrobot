import pytest

from app.agents.runtime import AccessDenied, AgentRegistry, SessionExecutor, ToolGateway
from app.contracts import AgentResult, AgentSpec, ContextScope, Limits, ToolCall, ToolSpec


def test_registry_rejects_missing_output_schema():
    registry = AgentRegistry()
    with pytest.raises(Exception):
        registry.register(AgentSpec("catalog", "v1", ()))


def test_gateway_isolates_account_and_requires_action_authorization():
    gateway = ToolGateway()
    gateway.register(ToolSpec("read_snapshot", "read", ("catalog",), ("account_id",)), lambda **kwargs: kwargs)
    scope = ContextScope("a1", "m1", product_ids=("p1",))
    allowed = gateway.call(ToolCall("read_snapshot", {"account_id": "a1"}, "r1", "read"), specialty="catalog", scope=scope)
    assert allowed["account_id"] == "a1"
    with pytest.raises(AccessDenied):
        gateway.call(ToolCall("read_snapshot", {"account_id": "a2"}, "r1", "read"), specialty="catalog", scope=scope)
    assert gateway.audit[-1]["status"] == "denied"


def test_executor_stops_at_step_limit_and_preserves_partial_result():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status",)))
    executor = SessionExecutor(registry)
    run = executor.start("t1", "health", ContextScope("a1", "m1"), limits=Limits(max_steps=0))
    result = executor.execute(run.run_id, lambda _: AgentResult("completed"))
    assert result.status == "blocked"
    assert result.errors[0]["code"] == "limit_exceeded"


def test_executor_rejects_structurally_invalid_callback_output():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status", "findings")))
    executor = SessionExecutor(registry)
    run = executor.start("t2", "health", ContextScope("a1", "m1"))
    result = executor.execute(run.run_id, lambda _: {"status": "completed"})
    assert result.status == "failed"
    assert result.errors[0]["code"] == "invalid_output"

