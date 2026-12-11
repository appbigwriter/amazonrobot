import pytest

from app.agents.runtime import AccessDenied, AgentRegistry, SessionExecutor, ToolGateway
from app.contracts import AgentResult, AgentSpec, ContextScope, Finding, Limits, ToolCall, ToolSpec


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


def test_gateway_isolates_operation_scope():
    gateway = ToolGateway()
    gateway.register(ToolSpec("read_snapshot", "read", ("catalog",), ("operation_id",)), lambda **kwargs: kwargs)
    scope = ContextScope("a1", "m1", operation_id="op-1")
    with pytest.raises(AccessDenied, match="operation_scope_mismatch"):
        gateway.call(ToolCall("read_snapshot", {"operation_id": "op-2"}, "r1", "read"), specialty="catalog", scope=scope)


def test_executor_stops_at_step_limit_and_preserves_partial_result():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status",)))
    executor = SessionExecutor(registry)
    run = executor.start("t1", "health", ContextScope("a1", "m1"), limits=Limits(max_steps=0))
    result = executor.execute(run.run_id, lambda _: AgentResult("completed"))
    assert result.status == "blocked"
    assert result.errors[0]["code"] == "limit_exceeded"


def test_executor_does_not_invoke_callback_when_cost_ceiling_is_zero():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status",)))
    executor = SessionExecutor(registry)
    run = executor.start("t-zero-cost", "health", ContextScope("a1", "m1"),
                         limits=Limits(max_steps=1, cost_ceiling=0))
    called = False

    def callback(_):
        nonlocal called
        called = True
        return AgentResult("completed")

    result = executor.execute(run.run_id, callback)
    assert not called
    assert result.status == "blocked"
    assert result.errors[0]["message"] == "cost_ceiling"
    assert run.steps == 0
    assert run.cost == 0
    assert result.usage == {"steps": 0, "cost": 0.0}


def test_executor_keeps_callback_result_as_partial_when_cost_limit_is_hit():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status", "findings")))
    executor = SessionExecutor(registry)
    run = executor.start("t-partial", "health", ContextScope("a1", "m1"),
                         limits=Limits(max_steps=1, cost_ceiling=0.1))
    partial = AgentResult("completed", findings=[Finding("useful", "useful finding")])

    def callback(current):
        current.cost = 0.2
        return partial

    result = executor.execute(run.run_id, callback)
    assert result.status == "blocked"
    assert result.findings == [Finding("useful", "useful finding")]
    assert result.errors[0]["message"] == "cost_ceiling"
    assert result.usage == {"steps": 1, "cost": 0.2}
    assert run.result is result
    assert executor.loop_guards[run.run_id].steps == run.steps == 1
    assert executor.loop_guards[run.run_id].cost == run.cost == 0.2


def test_executor_preserves_previous_partial_when_next_iteration_is_limited():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status", "findings")))
    executor = SessionExecutor(registry)
    run = executor.start("t-next-limit", "health", ContextScope("a1", "m1"),
                         limits=Limits(max_steps=1))
    first = executor.execute(run.run_id, lambda _: AgentResult("completed", findings=[Finding("kept", "kept")]))
    second = executor.execute(run.run_id, lambda _: AgentResult("completed", findings=[Finding("lost", "lost")]))
    assert first.status == "completed"
    assert second.status == "blocked"
    assert second.findings == [Finding("kept", "kept")]
    assert second.errors[0]["message"] == "max_steps"
    assert second.usage == {"steps": 1, "cost": 0.0}


def test_executor_pause_during_callback_blocks_next_change_and_keeps_trace():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status", "findings")))
    executor = SessionExecutor(registry)
    run = executor.start("t-pause-flight", "health", ContextScope("a1", "m1"),
                         limits=Limits(max_steps=2))

    def in_flight(current):
        executor.pause(current.run_id, "operator_requested")
        return AgentResult("completed", findings=[Finding("observed", "kept")])

    first = executor.execute(run.run_id, in_flight)
    second = executor.execute(run.run_id, lambda _: pytest.fail("paused run must not start another change"))
    assert first.status == "completed"
    assert second.status == "blocked"
    assert second.findings == [Finding("observed", "kept")]
    assert run.status == "paused"
    assert run.paused is True
    assert {event["event"] for event in run.audit} == {"paused", "limit"}


def test_registry_rejects_replacing_an_activated_version():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status",), policy={"temperature": 0.2}))
    with pytest.raises(Exception, match="agent_version_already_registered"):
        registry.register(AgentSpec("health", "v1", ("status",), policy={"temperature": 0.9}))


def test_execution_pins_an_exact_immutable_agent_configuration():
    policy = {"temperature": 0.2, "tools": {"read": True}}
    spec = AgentSpec("health", "v1", ("status",), policy=policy)
    registry = AgentRegistry()
    registry.register(spec)
    policy["temperature"] = 0.9
    run = SessionExecutor(registry).start("t-versioned", "health", ContextScope("a1", "m1"))

    run.agent.policy["tools"]["read"] = False
    resolved = registry.resolve("health", "v1")
    assert run.agent.version == "v1"
    assert run.agent.policy == {"temperature": 0.2, "tools": {"read": False}}
    assert resolved.policy == {"temperature": 0.2, "tools": {"read": True}}


def test_executor_uses_loop_guard_for_step_and_cost_limits():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status",)))
    executor = SessionExecutor(registry)
    run = executor.start("t-guard", "health", ContextScope("a1", "m1"), limits=Limits(max_steps=1, cost_ceiling=0.1))
    result = executor.execute(run.run_id, lambda current: (setattr(current, "cost", 0.2) or AgentResult("completed")))
    assert result.status == "blocked"
    assert result.errors[0]["message"] == "cost_ceiling"
    assert executor.loop_guards[run.run_id].steps == 1


def test_executor_rejects_structurally_invalid_callback_output():
    registry = AgentRegistry()
    registry.register(AgentSpec("health", "v1", ("status", "findings")))
    executor = SessionExecutor(registry)
    run = executor.start("t2", "health", ContextScope("a1", "m1"))
    result = executor.execute(run.run_id, lambda _: {"status": "completed"})
    assert result.status == "failed"
    assert result.errors[0]["code"] == "invalid_output"

