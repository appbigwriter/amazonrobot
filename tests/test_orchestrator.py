import pytest

from app.orchestrator import Orchestrator, PlanCycleError


def test_orchestrator_deduplicates_command_and_detects_cycles():
    orchestrator = Orchestrator()
    command = {"command_id": "c1", "context": {"account_id": "a1", "marketplace_id": "m1", "product_id": "p1"}, "objective": "diagnose catalog"}
    assert orchestrator.receive(command)["status"] == "contextualized"
    assert orchestrator.receive(command)["deduplicated"] is True
    with pytest.raises(PlanCycleError):
        orchestrator.plan(command, [
            {"task_id": "a", "specialty": "catalog", "depends_on": ["b"]},
            {"task_id": "b", "specialty": "health", "depends_on": ["a"]},
        ])


def test_synthesis_separates_fact_hypothesis_and_authorization():
    summary = Orchestrator().synthesize([{"status": "completed", "findings": [
        {"text": "observed", "classification": "confirmed"},
        {"text": "possible", "classification": "hypothesis"},
    ], "proposals": [{"ref": "p1", "authorization_required": True}]}])
    assert summary.facts == ("observed",)
    assert summary.hypotheses == ("possible",)
    assert summary.authorizations == ("p1",)


def test_low_visibility_plan_gates_ads_on_aptitude_and_intelligence_baseline():
    orchestrator = Orchestrator()
    command = {"command_id": "low-visibility", "context": {"account_id": "a1", "marketplace_id": "m1", "product_id": "p1"}, "objective": "Investigar baixa visibilidade"}

    plan = orchestrator.plan(command)

    assert [task.specialty for task in plan.tasks] == ["health", "intelligence", "ads"]
    assert plan.tasks[2].depends_on == ("task-1", "task-2")


def test_plan_prioritizes_only_tasks_that_are_ready_and_rejects_duplicate_ids():
    orchestrator = Orchestrator()
    command = {"command_id": "ordered", "context": {"account_id": "a1", "marketplace_id": "m1", "product_id": "p1"}, "objective": "diagnose"}
    plan = orchestrator.plan(command, [
        {"task_id": "blocked", "specialty": "ads", "depends_on": ["first"], "priority": 100},
        {"task_id": "first", "specialty": "health", "priority": 0},
        {"task_id": "independent", "specialty": "catalog", "priority": 50},
    ])
    assert [task.task_id for task in plan.tasks] == ["independent", "first", "blocked"]

    with pytest.raises(ValueError, match="duplicate_task_id:duplicate"):
        orchestrator.plan(command, [
            {"task_id": "duplicate", "specialty": "health"},
            {"task_id": "duplicate", "specialty": "catalog"},
        ])


def test_synthesis_surfaces_ads_logistics_capacity_conflict():
    summary = Orchestrator().synthesize([
        {"specialty": "ads", "status": "completed", "proposals": [{"ref": "expand-ads"}]},
        {"specialty": "logistics", "status": "blocked", "findings": [{"text": "capacidade insuficiente"}]},
    ])

    assert "ads_vs_logistics_capacity" in summary.conflicts
    assert summary.next_action == "resolve specialist conflicts"


def test_close_keeps_unknown_outcome_in_verification():
    orchestrator = Orchestrator()
    command = {"command_id": "close-1", "case_id": "case-close-1", "context": {"account_id": "a1", "marketplace_id": "m1", "product_id": "p1"}, "objective": "diagnose"}
    plan = orchestrator.plan({**command, "case_id": "case-close-1"}, [{"task_id": "task-1", "specialty": "health"}])
    result = orchestrator.close(plan.case_id, verified=False, unknown_outcome=True)
    assert result["status"] == "awaiting_verification"

