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

