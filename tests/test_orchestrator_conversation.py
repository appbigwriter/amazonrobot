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
