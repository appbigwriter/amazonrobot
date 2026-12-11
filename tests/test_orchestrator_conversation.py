from app.contracts import ContextScope
from team_amazon.api_service import WorkerPlatform


class AmbiguousConversationBackend:
    def __init__(self):
        self.records = []

    def dashboard_snapshot(self, scope):
        return {
            "products": [{"id": "p1", "name": "One"}, {"id": "p2", "name": "Two"}],
            "evidences": [], "cases": [],
        }

    def create_evidence(self, context, **kwargs):
        self.records.append(kwargs)
        return {"id": "e1", **kwargs}


class ExplicitSkuBackend(AmbiguousConversationBackend):
    def dashboard_snapshot(self, scope):
        return {
            "products": [{"id": "p1", "name": "One", "sku": "SKU-1"}, {"id": "p2", "name": "Two", "sku": "SKU-2"}],
            "evidences": [], "cases": [],
        }


def test_ambiguous_product_asks_before_model_case_or_jobs(monkeypatch):
    backend = AmbiguousConversationBackend()
    platform = WorkerPlatform(backend)
    called = False

    def fail_if_called(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("LLM must not run for an ambiguous product")

    monkeypatch.setattr("team_amazon.api_service.advise_operation", fail_if_called)
    result = platform.converse(
        ContextScope("op-1", "acct-1", "mkt-1"),
        command_id="cmd-ambiguous",
        message="Investigar baixa visibilidade",
    )

    assert result["status"] == "waiting_data"
    assert result["missing_data"] == ["product_id"]
    assert result["questions"] == ["Qual produto deve ser analisado?"]
    assert "case_id" not in result
    assert result["agent_jobs"] == []
    assert called is False


def test_multiple_products_accepts_an_explicit_sku(monkeypatch):
    platform = WorkerPlatform(ExplicitSkuBackend())
    monkeypatch.setattr("team_amazon.api_service.advise_operation", lambda *args, **kwargs: {
        "answer": "ok", "questions": [], "facts": [], "hypotheses": [],
        "missing_data": [], "evidence_refs": [], "provider": "fixture", "usage": {},
    })
    platform.create_case = lambda *args, **kwargs: {"id": "case-1"}
    platform.dispatch_orchestrator_tasks = lambda *args, **kwargs: []

    result = platform.converse(
        ContextScope("op-1", "acct-1", "mkt-1"),
        command_id="cmd-sku",
        message="Investigar baixa visibilidade do SKU-2",
    )

    assert result["status"] == "advice"
    assert result["case_id"] == "case-1"
