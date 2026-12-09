import pytest

from team_amazon.contracts import DomainError
from team_amazon.sync_service import CheckpointSync


class FakeCheckpointRepo:
    def __init__(self):
        self.checkpoints = {}
        self.saved = []

    def get_checkpoint(self, context, provider):
        return self.checkpoints.get((context["operation_id"], context["account_id"], context["marketplace_id"], provider))

    def save_checkpoint(self, context, provider, **values):
        key = (context["operation_id"], context["account_id"], context["marketplace_id"], provider)
        current = dict(self.checkpoints.get(key) or {})
        if values["status"] == "failed" and values["next_token"] is None:
            values["next_token"] = current.get("next_token")
        current.update({"provider": provider, **values})
        self.checkpoints[key] = current
        self.saved.append(dict(current))
        return current


def test_sync_persists_before_advancing_and_deduplicates_page_skus():
    repository = FakeCheckpointRepo()
    persisted = []
    pages = {None: {"items": [{"sku": "A"}, {"sku": "A"}], "next_token": "page-2"}, "page-2": {"items": [{"sku": "B"}], "next_token": None}}
    result = CheckpointSync(repository).run({"operation_id": "op", "account_id": "a", "marketplace_id": "m"}, "amazon", fetch_page=lambda token: pages[token], persist_page=lambda items: persisted.append([item["sku"] for item in items]))
    assert result.status == "completed"
    assert persisted == [["A"], ["B"]]
    assert [checkpoint["status"] for checkpoint in repository.saved] == ["partial", "completed"]


def test_sync_resumes_failed_checkpoint_and_preserves_cursor_on_failure():
    repository = FakeCheckpointRepo()
    context = {"operation_id": "op", "account_id": "a", "marketplace_id": "m"}
    repository.save_checkpoint(context, "amazon", next_token="resume-at", status="failed", items_seen=3)
    calls = []
    def fetch(token):
        calls.append(token)
        raise RuntimeError("provider timeout")
    with pytest.raises(DomainError, match="checkpoint"):
        CheckpointSync(repository).run(context, "amazon", fetch_page=fetch, persist_page=lambda items: None)
    assert calls == ["resume-at"]
    assert repository.checkpoints[("op", "a", "m", "amazon")]["next_token"] == "resume-at"
    assert repository.checkpoints[("op", "a", "m", "amazon")]["status"] == "failed"


def test_sync_rejects_invalid_items_without_advancing_checkpoint():
    repository = FakeCheckpointRepo()
    with pytest.raises(DomainError, match="SKU"):
        CheckpointSync(repository).run({"operation_id": "op", "account_id": "a", "marketplace_id": "m"}, "amazon", fetch_page=lambda token: {"items": [{"name": "missing"}]}, persist_page=lambda items: None)
    assert repository.saved[-1]["status"] == "failed"
    assert repository.saved[-1]["items_seen"] == 0

