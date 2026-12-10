from team_amazon.worker import AgentWorkerDaemon, WorkerContext, _default_contexts


class PersistedContexts:
    def list_worker_contexts(self):
        return [{
            "operation_id": "op-1", "account_id": "seller-1",
            "marketplace_id": "A2Q3Y263D00KWC", "currency": "BRL",
            "timezone": "America/Sao_Paulo",
        }]


def test_worker_prefers_active_persisted_contexts():
    contexts = _default_contexts(PersistedContexts())
    assert len(contexts) == 1
    assert contexts[0].operation_id == "op-1"
    assert contexts[0].currency == "BRL"
    assert contexts[0].timezone == "America/Sao_Paulo"


class SyncPlatform:
    def run_checkpoint_sync(self, context, *, provider):
        assert provider == "amazon_sp_api_reports"
        return {"status": "completed", "items_seen": 2, "pages": 1, "external_mutation": False}

    def list_agent_jobs(self, _context):
        return []


def test_worker_runs_reports_sync_only_when_explicitly_enabled(monkeypatch):
    context = WorkerContext("op-sync", "seller-sync", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(SyncPlatform(), report_sync_interval_seconds=30)
    monkeypatch.setenv("AMAZON_SP_API_REPORTS_ENABLED", "true")
    results = daemon.sync_reports_if_due([context], force=True)
    assert results[0]["status"] == "completed"
    assert daemon.last_sync_results[0]["items_seen"] == 2


def test_worker_skips_reports_sync_when_opt_in_is_missing(monkeypatch):
    context = WorkerContext("op-sync-off", "seller-sync", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(SyncPlatform(), report_sync_interval_seconds=30)
    monkeypatch.delenv("AMAZON_SP_API_REPORTS_ENABLED", raising=False)
    assert daemon.sync_reports_if_due([context], force=True) == []

