import os
import sys
import time

from team_amazon.worker import AgentWorkerDaemon, WorkerContext, _default_contexts, main


class PersistedContexts:
    def list_worker_contexts(self):
        return [{
            "operation_id": "op-1", "account_id": "seller-1",
            "marketplace_id": "A2Q3Y263D00KWC", "currency": "BRL",
            "timezone": "America/Sao_Paulo",
        }]


def test_worker_prefers_active_persisted_contexts(monkeypatch):
    for name in ("CONTROL_TOWER_PROJECT_ID", "AMAZON_SP_API_SELLER_ID", "AMAZON_MARKETPLACE_ID"):
        monkeypatch.delenv(name, raising=False)
    contexts = _default_contexts(PersistedContexts())
    assert len(contexts) == 1
    assert contexts[0].operation_id == "op-1"
    assert contexts[0].currency == "BRL"
    assert contexts[0].timezone == "America/Sao_Paulo"


def test_worker_adds_configured_context_when_persisted_contexts_do_not_include_it(monkeypatch):
    monkeypatch.setenv("CONTROL_TOWER_PROJECT_ID", "env-op")
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", "env-seller")
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", "env-market")
    contexts = _default_contexts(PersistedContexts())
    assert [(item.operation_id, item.account_id, item.marketplace_id) for item in contexts] == [
        ("op-1", "seller-1", "A2Q3Y263D00KWC"), ("env-op", "env-seller", "env-market")
    ]


def test_worker_writes_heartbeat_and_healthcheck_rejects_stale_marker(tmp_path, monkeypatch):
    heartbeat = tmp_path / "worker.heartbeat"
    daemon = AgentWorkerDaemon(object(), heartbeat_path=heartbeat)
    assert heartbeat.exists()
    assert '"pid"' in heartbeat.read_text(encoding="utf-8")

    monkeypatch.setenv("TEAM_AMAZON_WORKER_HEARTBEAT_PATH", str(heartbeat))
    monkeypatch.setenv("TEAM_AMAZON_WORKER_HEARTBEAT_MAX_AGE_SECONDS", "5")
    monkeypatch.setattr(sys, "argv", ["team_amazon.worker", "--healthcheck"])
    assert main() == 0

    old = time.time() - 30
    os.utime(heartbeat, (old, old))
    assert main() == 1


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
    monkeypatch.setenv("AMAZON_SP_API_REPORT_TYPE", "GET_MERCHANT_LISTINGS_ALL_DATA")
    results = daemon.sync_reports_if_due([context], force=True)
    assert results[0]["status"] == "completed"
    assert daemon.last_sync_results[0]["items_seen"] == 2


def test_worker_blocks_reports_sync_without_report_type(monkeypatch):
    context = WorkerContext("op-sync-missing-type", "seller-sync", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(SyncPlatform(), report_sync_interval_seconds=30)
    monkeypatch.setenv("AMAZON_SP_API_REPORTS_ENABLED", "true")
    monkeypatch.delenv("AMAZON_SP_API_REPORT_TYPE", raising=False)
    results = daemon.sync_reports_if_due([context], force=True)
    assert results == [{
        "context": "op-sync-missing-type", "status": "blocked",
        "error_code": "report_type_required", "required_env": "AMAZON_SP_API_REPORT_TYPE",
        "external_mutation": False,
    }]


def test_worker_skips_reports_sync_when_opt_in_is_missing(monkeypatch):
    context = WorkerContext("op-sync-off", "seller-sync", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(SyncPlatform(), report_sync_interval_seconds=30)
    monkeypatch.delenv("AMAZON_SP_API_REPORTS_ENABLED", raising=False)
    assert daemon.sync_reports_if_due([context], force=True) == []


class AdsSyncPlatform:
    def run_ads_sync(self, context):
        return {"status": "completed", "items_seen": 3, "external_mutation": False}


def test_worker_runs_ads_sync_only_when_explicitly_enabled(monkeypatch):
    context = WorkerContext("op-ads", "seller-ads", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(AdsSyncPlatform(), ads_sync_interval_seconds=60)
    monkeypatch.setenv("AMAZON_ADS_SYNC_ENABLED", "true")
    results = daemon.sync_ads_if_due([context], force=True)
    assert results[0]["status"] == "completed"
    assert results[0]["items_seen"] == 3


def test_worker_skips_ads_sync_when_opt_in_is_missing(monkeypatch):
    context = WorkerContext("op-ads-off", "seller-ads", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(AdsSyncPlatform(), ads_sync_interval_seconds=60)
    monkeypatch.delenv("AMAZON_ADS_SYNC_ENABLED", raising=False)
    assert daemon.sync_ads_if_due([context], force=True) == []


class CatalogPricingSyncPlatform:
    def list_products(self, _context):
        return [{"asin": "b000123456"}, {"asin": "B000123456"}, {"asin": None}]

    def sync_catalog_pricing(self, context, *, asin, include_catalog, include_pricing):
        assert context.operation_id == "op-catalog"
        assert asin == "B000123456"
        assert include_catalog is True and include_pricing is True
        return {"status": "observed", "asin": asin, "external_mutation": False}


def test_worker_runs_catalog_pricing_sync_bounded_and_opt_in(monkeypatch):
    context = WorkerContext("op-catalog", "seller-catalog", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(CatalogPricingSyncPlatform(), catalog_pricing_sync_interval_seconds=120)
    monkeypatch.setenv("AMAZON_SP_API_CATALOG_PRICING_ENABLED", "true")
    results = daemon.sync_catalog_pricing_if_due([context], force=True)
    assert results == [{"context": "op-catalog", "status": "observed", "asin": "B000123456", "external_mutation": False}]


def test_worker_honors_catalog_only_opt_in_without_forcing_pricing(monkeypatch):
    class CatalogOnlyPlatform:
        def list_products(self, _context):
            return [{"asin": "B000123456"}]

        def sync_catalog_pricing(self, _context, *, asin, include_catalog, include_pricing):
            assert asin == "B000123456"
            assert include_catalog is True and include_pricing is False
            return {"status": "observed", "asin": asin, "external_mutation": False}

    context = WorkerContext("op-catalog-only", "seller-catalog", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(CatalogOnlyPlatform(), catalog_pricing_sync_interval_seconds=120)
    monkeypatch.setenv("AMAZON_SP_API_CATALOG_ENABLED", "true")
    monkeypatch.delenv("AMAZON_SP_API_PRICING_ENABLED", raising=False)
    monkeypatch.delenv("AMAZON_SP_API_CATALOG_PRICING_ENABLED", raising=False)
    assert daemon.sync_catalog_pricing_if_due([context], force=True) == [{
        "context": "op-catalog-only", "status": "observed", "asin": "B000123456", "external_mutation": False,
    }]


def test_worker_reports_invalid_persisted_asin_without_calling_amazon(monkeypatch):
    class InvalidAsinPlatform:
        def list_products(self, _context):
            return [{"asin": "B004RLS"}]

        def sync_catalog_pricing(self, *args, **kwargs):
            raise AssertionError("invalid ASIN must not reach the connector")

    context = WorkerContext("op-catalog-invalid", "seller-catalog", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(InvalidAsinPlatform(), catalog_pricing_sync_interval_seconds=120)
    monkeypatch.setenv("AMAZON_SP_API_CATALOG_PRICING_ENABLED", "true")
    assert daemon.sync_catalog_pricing_if_due([context], force=True) == [{
        "context": "op-catalog-invalid", "asin": "B004RLS", "status": "blocked",
        "error_code": "asin_invalid", "external_mutation": False,
    }]


def test_worker_skips_catalog_pricing_without_opt_in(monkeypatch):
    context = WorkerContext("op-catalog-off", "seller-catalog", "ATVPDKIKX0DER")
    daemon = AgentWorkerDaemon(CatalogPricingSyncPlatform(), catalog_pricing_sync_interval_seconds=120)
    monkeypatch.delenv("AMAZON_SP_API_CATALOG_PRICING_ENABLED", raising=False)
    assert daemon.sync_catalog_pricing_if_due([context], force=True) == []


class FailingJobPlatform:
    def __init__(self):
        self.failed = []

    def list_agent_jobs(self, _context):
        return [{"id": "job-1", "version": 3, "status": "queued"}]

    def run_agent_job(self, _context, _job_id, *, expected_version, actor_id):
        assert expected_version == 3 and actor_id == "worker:daemon"
        raise RuntimeError("provider temporarily unavailable")

    def mark_agent_job_failed(self, _context, job_id, *, error):
        self.failed.append((job_id, error))
        return {"id": job_id, "status": "failed", "error": error}


def test_worker_persists_failure_and_continues_after_job_exception(monkeypatch):
    monkeypatch.delenv("AMAZON_SP_API_REPORTS_ENABLED", raising=False)
    monkeypatch.delenv("AMAZON_SP_API_CATALOG_PRICING_ENABLED", raising=False)
    platform = FailingJobPlatform()
    daemon = AgentWorkerDaemon(platform, report_sync_interval_seconds=30)
    result = daemon.run_once([WorkerContext("op-1", "seller-1", "market-1")])
    assert result[0]["status"] == "failed"
    assert platform.failed[0][0] == "job-1"
    assert platform.failed[0][1]["code"] == "agent_job_failed"


class ClaimPlatform:
    def __init__(self):
        self.claimed = 0
        self.ran = []

    def claim_next_agent_job(self, _context):
        self.claimed += 1
        if self.claimed == 1:
            return {"id": "job-claim", "version": 4, "status": "running"}
        return None

    def run_agent_job(self, _context, job_id, *, expected_version, actor_id):
        self.ran.append((job_id, expected_version, actor_id))
        return {"id": job_id, "status": "completed"}


def test_worker_uses_atomic_claim_path_until_queue_is_empty(monkeypatch):
    monkeypatch.delenv("AMAZON_SP_API_REPORTS_ENABLED", raising=False)
    monkeypatch.delenv("AMAZON_SP_API_CATALOG_PRICING_ENABLED", raising=False)
    platform = ClaimPlatform()
    daemon = AgentWorkerDaemon(platform, report_sync_interval_seconds=30)
    result = daemon.run_once([WorkerContext("op-claim", "seller-claim", "market-claim")])
    assert result == [{"id": "job-claim", "status": "completed"}]
    assert platform.ran == [("job-claim", 4, "worker:daemon")]
    assert platform.claimed == 2

