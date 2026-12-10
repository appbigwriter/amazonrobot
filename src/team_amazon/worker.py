"""Persistent Agent Job Worker Daemon (SPEC-25 / Ponto 6).

Polls queued agent jobs across configured operation contexts, respects
PauseBarrier, executes registered specialists via ToolGateway + SessionExecutor,
and records usage_events. Can run single-shot (`--once`) for verification or
continuously as a dedicated daemon process outside the HTTP worker thread.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .api_service import WorkerPlatform
from .persistence import PostgresPersistence


@dataclass(frozen=True)
class WorkerContext:
    operation_id: str
    account_id: str
    marketplace_id: str
    currency: str = "USD"
    timezone: str = "UTC"


def _usable_asin(value: object) -> str | None:
    """Return a normalized ASIN only when it is safe for Catalog/Pricing reads.

    The Amazon Catalog and Pricing endpoints require an ASIN-shaped identifier.
    Persisted products can be incomplete while onboarding is still in progress;
    those rows must be reported as data-quality blockers rather than triggering
    outbound requests with a truncated or placeholder identifier.
    """
    asin = str(value or "").strip().upper()
    if not (10 <= len(asin) <= 20) or not asin.isalnum():
        return None
    return asin


class AgentWorkerDaemon:
    """Poll-and-execute worker for persisted ``agent_jobs``."""

    def __init__(self, platform: WorkerPlatform, *, poll_interval_seconds: float = 5.0,
                 report_sync_interval_seconds: float | None = None,
                 ads_sync_interval_seconds: float | None = None,
                 catalog_pricing_sync_interval_seconds: float | None = None,
                 heartbeat_path: str | Path | None = None) -> None:
        self.platform = platform
        self.poll_interval_seconds = max(0.5, float(poll_interval_seconds))
        configured_sync = report_sync_interval_seconds if report_sync_interval_seconds is not None else float(
            os.getenv("TEAM_AMAZON_REPORT_SYNC_INTERVAL_SECONDS", "900") or "900"
        )
        self.report_sync_interval_seconds = max(30.0, configured_sync)
        configured_ads_sync = ads_sync_interval_seconds if ads_sync_interval_seconds is not None else float(
            os.getenv("TEAM_AMAZON_ADS_SYNC_INTERVAL_SECONDS", "900") or "900"
        )
        self.ads_sync_interval_seconds = max(60.0, configured_ads_sync)
        configured_catalog_sync = catalog_pricing_sync_interval_seconds if catalog_pricing_sync_interval_seconds is not None else float(
            os.getenv("TEAM_AMAZON_CATALOG_PRICING_SYNC_INTERVAL_SECONDS", "1800") or "1800"
        )
        self.catalog_pricing_sync_interval_seconds = max(120.0, configured_catalog_sync)
        self._last_report_sync = 0.0
        self._last_ads_sync = 0.0
        self._last_catalog_pricing_sync = 0.0
        self.last_sync_results: list[dict[str, Any]] = []
        self.last_ads_sync_results: list[dict[str, Any]] = []
        self.last_catalog_pricing_sync_results: list[dict[str, Any]] = []
        self.heartbeat_path = Path(heartbeat_path or os.getenv(
            "TEAM_AMAZON_WORKER_HEARTBEAT_PATH", "/tmp/team-amazon-worker.heartbeat"))
        self._stop = False
        self._write_heartbeat()

    def _write_heartbeat(self) -> None:
        """Write a non-secret liveness marker for the container healthcheck."""
        try:
            self.heartbeat_path.parent.mkdir(parents=True, exist_ok=True)
            self.heartbeat_path.write_text(
                json.dumps({"pid": os.getpid(), "updated_at": datetime.now(timezone.utc).isoformat()}),
                encoding="utf-8")
        except OSError:
            # A read-only filesystem must not stop the worker; process-level
            # supervision remains the fallback in that environment.
            return

    def stop(self) -> None:
        self._stop = True

    def run_once(self, contexts: list[Any]) -> list[dict[str, Any]]:
        self._write_heartbeat()
        self.sync_reports_if_due(contexts)
        self.sync_ads_if_due(contexts)
        self.sync_catalog_pricing_if_due(contexts)
        processed: list[dict[str, Any]] = []
        for context in contexts:
            # Claim atomically in the database so multiple worker processes
            # cannot execute the same queued job.
            claim = getattr(self.platform, "claim_next_agent_job", None)
            if callable(claim):
                jobs = iter(lambda: claim(context), None)
            else:
                jobs = iter(job for job in self.platform.list_agent_jobs(context)
                            if job.get("status") == "queued")
            for job in jobs:
                job_id = str(job["id"])
                try:
                    result = self.platform.run_agent_job(
                        context,
                        job_id,
                        expected_version=int(job["version"]),
                        actor_id="worker:daemon",
                    )
                    processed.append(result)
                except Exception as exc:
                    # A bad provider response or specialist must not terminate
                    # the daemon and starve the remaining queue. Persist the
                    # failure when the platform supports it; the lease-based
                    # claim path also makes a hard process restart recoverable.
                    error = {
                        "code": str(getattr(exc, "code", "agent_job_failed")),
                        "message": str(exc)[:500],
                    }
                    failed = None
                    mark_failed = getattr(self.platform, "mark_agent_job_failed", None)
                    if callable(mark_failed):
                        try:
                            failed = mark_failed(context, job_id, error=error)
                        except Exception:
                            failed = None
                    processed.append(failed or {
                        "id": job_id, "status": "failed", "error": error,
                    })
        return processed

    def sync_reports_if_due(self, contexts: list[Any], *, force: bool = False) -> list[dict[str, Any]]:
        """Run opted-in Reports sync without allowing provider failure to kill jobs."""
        enabled = os.getenv("AMAZON_SP_API_REPORTS_ENABLED", "").strip().lower() == "true"
        report_type = os.getenv("AMAZON_SP_API_REPORT_TYPE", "").strip()
        now = time.monotonic()
        if not enabled or (not force and now - self._last_report_sync < self.report_sync_interval_seconds):
            return []
        self._last_report_sync = now
        results: list[dict[str, Any]] = []
        for context in contexts:
            context_id = context.operation_id if hasattr(context, "operation_id") else str(context)
            if not report_type:
                results.append({
                    "context": context_id,
                    "status": "blocked",
                    "error_code": "report_type_required",
                    "required_env": "AMAZON_SP_API_REPORT_TYPE",
                    "external_mutation": False,
                })
                continue
            try:
                result = self.platform.run_checkpoint_sync(context, provider="amazon_sp_api_reports")
                results.append({"context": context_id, **dict(result)})
            except Exception as exc:
                results.append({
                    "context": context_id,
                    "status": "failed",
                    "error_code": str(getattr(exc, "code", "reports_sync_failed")),
                    "external_mutation": False,
                })
        self.last_sync_results = results
        return results

    def sync_ads_if_due(self, contexts: list[Any], *, force: bool = False) -> list[dict[str, Any]]:
        """Run opted-in, read-only Ads campaign sync without mutating campaigns."""
        enabled = os.getenv("AMAZON_ADS_SYNC_ENABLED", "").strip().lower() == "true"
        now = time.monotonic()
        if not enabled or (not force and now - self._last_ads_sync < self.ads_sync_interval_seconds):
            return []
        self._last_ads_sync = now
        results: list[dict[str, Any]] = []
        for context in contexts:
            try:
                result = self.platform.run_ads_sync(context)
                results.append({"context": context.operation_id if hasattr(context, "operation_id") else str(context), **dict(result)})
            except Exception as exc:
                results.append({
                    "context": context.operation_id if hasattr(context, "operation_id") else str(context),
                    "status": "failed", "error_code": str(getattr(exc, "code", "ads_sync_failed")),
                    "external_mutation": False,
                })
        self.last_ads_sync_results = results
        return results

    def sync_catalog_pricing_if_due(self, contexts: list[Any], *, force: bool = False) -> list[dict[str, Any]]:
        """Run opt-in, bounded Catalog/Pricing reads for persisted products."""
        combined = os.getenv("AMAZON_SP_API_CATALOG_PRICING_ENABLED", "").strip().lower() == "true"
        catalog_raw = os.getenv("AMAZON_SP_API_CATALOG_ENABLED", "").strip()
        pricing_raw = os.getenv("AMAZON_SP_API_PRICING_ENABLED", "").strip()
        catalog_enabled = catalog_raw.lower() == "true" if catalog_raw else combined
        pricing_enabled = pricing_raw.lower() == "true" if pricing_raw else combined
        now = time.monotonic()
        if not (catalog_enabled or pricing_enabled) or (not force and now - self._last_catalog_pricing_sync < self.catalog_pricing_sync_interval_seconds):
            return []
        self._last_catalog_pricing_sync = now
        try:
            max_items = max(1, min(500, int(os.getenv("TEAM_AMAZON_CATALOG_PRICING_MAX_ITEMS", "50") or "50")))
        except ValueError:
            max_items = 50
        results: list[dict[str, Any]] = []
        for context in contexts:
            try:
                products = self.platform.list_products(context)
                candidates = list(dict.fromkeys(str(item.get("asin")).strip().upper()
                                                for item in products
                                                if isinstance(item, dict) and item.get("asin")))[:max_items]
                for raw_asin in candidates:
                    asin = _usable_asin(raw_asin)
                    if asin is None:
                        results.append({"context": context.operation_id if hasattr(context, "operation_id") else str(context),
                                        "asin": raw_asin, "status": "blocked",
                                        "error_code": "asin_invalid", "external_mutation": False})
                        continue
                    result = self.platform.sync_catalog_pricing(
                        context, asin=asin, include_catalog=catalog_enabled, include_pricing=pricing_enabled)
                    results.append({"context": context.operation_id if hasattr(context, "operation_id") else str(context),
                                    "asin": asin, **dict(result)})
            except Exception as exc:
                results.append({
                    "context": context.operation_id if hasattr(context, "operation_id") else str(context),
                    "status": "failed", "error_code": str(getattr(exc, "code", "catalog_pricing_sync_failed")),
                    "external_mutation": False,
                })
        self.last_catalog_pricing_sync_results = results
        return results

    def run_forever(self, contexts: list[Any]) -> None:
        while not self._stop:
            self.run_once(contexts)
            time.sleep(self.poll_interval_seconds)


def _default_contexts(db: PostgresPersistence | None = None) -> list[WorkerContext]:
    contexts: list[WorkerContext] = []
    if db is not None and hasattr(db, "list_worker_contexts"):
        try:
            persisted = db.list_worker_contexts()
        except Exception:
            persisted = []
        contexts = [WorkerContext(
                operation_id=str(row["operation_id"]),
                account_id=str(row["account_id"]),
                marketplace_id=str(row["marketplace_id"]),
                currency=str(row.get("currency") or "USD"),
                timezone=str(row.get("timezone") or "UTC"),
            ) for row in persisted]
    operation_id = os.getenv("CONTROL_TOWER_PROJECT_ID", "").strip()
    account_id = os.getenv("AMAZON_SP_API_SELLER_ID", "").strip()
    marketplace_id = os.getenv("AMAZON_MARKETPLACE_ID", "").strip()
    if operation_id and account_id and marketplace_id and not any(
        item.operation_id == operation_id and item.account_id == account_id and item.marketplace_id == marketplace_id
        for item in contexts
    ):
        contexts.append(WorkerContext(operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id))
    return contexts


def main() -> int:
    parser = argparse.ArgumentParser(description="Team Amazon background agent job worker")
    parser.add_argument("--once", action="store_true", help="Process queued jobs once and exit")
    parser.add_argument("--poll-seconds", type=float, default=5.0, help="Polling interval in seconds")
    parser.add_argument("--healthcheck", action="store_true", help="Validate the worker heartbeat and exit")
    args = parser.parse_args()

    if args.healthcheck:
        heartbeat = Path(os.getenv(
            "TEAM_AMAZON_WORKER_HEARTBEAT_PATH", "/tmp/team-amazon-worker.heartbeat"))
        try:
            max_age = max(5.0, float(os.getenv("TEAM_AMAZON_WORKER_HEARTBEAT_MAX_AGE_SECONDS", "120") or "120"))
            age = time.time() - heartbeat.stat().st_mtime
            return 0 if age <= max_age else 1
        except (OSError, ValueError):
            return 1

    dsn = os.getenv("DATABASE_URL", "").strip()
    if not dsn:
        print(json.dumps({"status": "skipped", "reason": "DATABASE_URL_not_configured"}))
        return 0
    with PostgresPersistence(dsn) as db:
        contexts = _default_contexts(db)
        if not contexts:
            print(json.dumps({"status": "skipped", "reason": "default_context_not_configured"}))
            return 0
        platform = WorkerPlatform(db)
        daemon = AgentWorkerDaemon(platform, poll_interval_seconds=args.poll_seconds)
        signal.signal(signal.SIGINT, lambda *_: daemon.stop())
        signal.signal(signal.SIGTERM, lambda *_: daemon.stop())
        if args.once:
            items = daemon.run_once(contexts)
            print(json.dumps({"status": "ok", "processed": len(items), "jobs": items,
                              "report_sync": daemon.last_sync_results,
                              "ads_sync": daemon.last_ads_sync_results,
                              "catalog_pricing_sync": daemon.last_catalog_pricing_sync_results}, default=str))
            return 0
        daemon.run_forever(contexts)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
