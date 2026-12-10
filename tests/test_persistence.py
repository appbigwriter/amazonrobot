"""PostgreSQL roundtrip tests; skipped when DATABASE_URL is not configured."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from team_amazon.contracts import ConflictError, DomainError
from team_amazon.persistence import PostgresPersistence
from team_amazon.persistence import CONNECT_TIMEOUT_SECONDS, LOCK_TIMEOUT_MS, STATEMENT_TIMEOUT_MS


def _dsn() -> str | None:
    value = os.environ.get("DATABASE_URL")
    if value:
        return value
    env_file = Path(__file__).parents[1] / ".env"
    if not env_file.exists():
        return None
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


@pytest.mark.integration
def test_postgres_contextual_roundtrip_and_idempotency():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL is not configured")
    context = {"operation_id": f"persistence-test-{uuid4()}", "account_id": "persistence-account", "marketplace_id": "persistence-marketplace"}
    other_context = {**context, "account_id": "other-account"}
    persistence = PostgresPersistence(dsn)
    try:
        with persistence:
            assert set(persistence.migrate()).issubset({"001_custom_amazonrobot.sql", "002_onboarding_sessions.sql", "003_runtime_governance.sql", "004_conceptual_domain.sql", "005_external_snapshots.sql", "006_context_discovery.sql", "007_case_scope.sql", "008_case_workflow.sql"})
            assert persistence.migrate() == []
            with persistence.conn.cursor() as cur:
                rows = cur.execute("SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname='custom_amazonrobot'").fetchall()
                assert {row["tablename"] for row in rows} >= {"products", "cases", "tasks", "evidences", "proposals", "approval_decisions", "executions", "pause_barriers", "export_jobs", "audit_events", "idempotency_keys", "schema_migrations"}
                managed = {row["tablename"]: row["rowsecurity"] for row in rows}
                assert all(managed[name] for name in ("products", "cases", "tasks", "evidences", "proposals", "approval_decisions", "executions", "pause_barriers", "export_jobs", "audit_events", "idempotency_keys", "schema_migrations")), managed
                policies = cur.execute("SELECT tablename FROM pg_policies WHERE schemaname='custom_amazonrobot'").fetchall()
                assert {row["tablename"] for row in policies} >= {"products", "cases", "tasks", "evidences", "proposals", "approval_decisions", "executions", "pause_barriers", "export_jobs", "audit_events", "idempotency_keys"}
            first = persistence.create_product(context, name="Roundtrip", asin="B-TEST", sku="SKU-TEST", currency="USD", attributes={"color": "blue"}, observed={"price": 10}, idempotency_key="product-once")
            again = persistence.create_product(context, name="Should not duplicate", idempotency_key="product-once")
            assert again["id"] == first["id"]
            with pytest.raises(DomainError, match="idempotência"):
                persistence.create_product(other_context, name="Cross-context", idempotency_key="product-once")
            concurrent_contexts = [{"operation_id": f"persistence-thread-{uuid4()}", "account_id": "thread-account", "marketplace_id": "thread-marketplace"} for _ in range(2)]
            def create_concurrent(item):
                return persistence.create_product(item, name="Concurrent", idempotency_key="thread-once")
            with ThreadPoolExecutor(max_workers=2) as executor:
                concurrent_products = list(executor.map(create_concurrent, concurrent_contexts))
            assert len({item["id"] for item in concurrent_products}) == 2
            assert persistence.get_product(context, first["id"])["sku"] == "SKU-TEST"
            assert persistence.get_product(other_context, first["id"]) is None
            assert persistence.list_products(other_context) == []
            with pytest.raises(ConflictError):
                persistence.update_product(other_context, first["id"], expected_version=1, name="cross-context")
            updated = persistence.update_product(context, first["id"], expected_version=1, name="Roundtrip updated")
            assert updated["version"] == 2
            updated = persistence.update_product(context, first["id"], expected_version=2, observed={"price": 11})
            assert updated["version"] == 3
            with pytest.raises(ConflictError):
                persistence.update_product(context, first["id"], expected_version=2, name="stale")

            case = persistence.create_case(context, report="report", hypothesis="hypothesis", idempotency_key="case-once")
            assert persistence.get_case(context, case["id"])["id"] == case["id"]
            assert persistence.list_cases(other_context) == []
            task = persistence.create_task(context, case_id=case["id"], title="Verify", assignee="operator", criterion="evidence", idempotency_key="task-once")
            assert persistence.update_task(context, task["id"], expected_version=1, status="in_progress")["version"] == 2
            with pytest.raises(ConflictError):
                persistence.update_task(context, task["id"], expected_version=1, status="todo")
            ensured = persistence.ensure_tasks(context, case_id=case["id"], tasks=[{"id": task["id"], "title": "Overwrite attempt", "assignee": "other", "criterion": "other", "priority": 99}, {"id": str(uuid4()), "title": "Second", "assignee": "operator", "criterion": "evidence"}])
            assert len(ensured) == 2 and ensured[0]["status"] == "in_progress"
            assert persistence.list_tasks(context, case_id=case["id"])[0]["id"] == task["id"]
            assert persistence.list_tasks(other_context) == []
            with pytest.raises(DomainError):
                persistence.create_task(other_context, case_id=case["id"], title="Cross", assignee="operator", criterion="blocked")
            with pytest.raises(DomainError):
                persistence.create_proposal(other_context, case_id=case["id"], offer_ref="cross", revision=1, payload={})
            evidence = persistence.create_evidence(context, source_type="text/csv", source_ref="fixture.csv", checksum="fixture-checksum", classification="report", observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc), idempotency_key="evidence-once")
            assert persistence.list_evidences(context)[0]["id"] == evidence["id"]
            assert persistence.list_evidences(other_context) == []
            snapshot = persistence.persist_external_snapshot(
                context, provider="fixture-provider", snapshot_ref="fixture-snapshot",
                checksum="fixture-snapshot-checksum", payload={"rows": [{"sku": "SKU-1"}]},
                row_count=1, status="observed", observed_at=datetime.now(timezone.utc),
                evidence_id=evidence["id"],
            )
            assert snapshot["provider"] == "fixture-provider"
            assert persistence.list_external_snapshots(context, provider="fixture-provider")[0]["id"] == snapshot["id"]
            report_one = persistence.create_evidence(context, source_type="manual:business_report", source_ref="report-one.csv", checksum=f"report-one-{uuid4()}", classification="report", observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc), metadata={"rows": [{"sku": "SKU-1"}], "warnings": []})
            report_two = persistence.create_evidence(context, source_type="manual:business_report", source_ref="report-two.csv", checksum=f"report-two-{uuid4()}", classification="report", observed_at=datetime.now(timezone.utc), collected_at=datetime.now(timezone.utc), metadata={"rows": [{"sku": "SKU-2"}], "warnings": ["delayed"]})
            report_page = persistence.list_evidences_page(context, source_type="manual:business_report", limit=1)
            assert report_page["total"] == 2 and len(report_page["items"]) == 1 and report_page["next_cursor"] == 1
            assert report_page["has_partial"] is True
            assert persistence.list_evidences_page(other_context, source_type="manual:business_report")["items"] == []
            proposal = persistence.create_proposal(context, case_id=case["id"], offer_ref="offer-fixture", revision=1, payload={"title": "new"}, idempotency_key="proposal-once")
            assert persistence.list_proposals(context)[0]["id"] == proposal["id"]
            assert persistence.list_proposals(other_context) == []
            with pytest.raises(ConflictError):
                persistence.approve_proposal(context, proposal["id"], revision=1, expected_payload={"title": "changed"})
            assert persistence.approve_proposal(context, proposal["id"], revision=1, expected_payload={"title": "new"})["status"] == "approved"
            decision_proposal = persistence.create_proposal(context, case_id=case["id"], offer_ref="offer-approval", revision=2, payload={"title": "v2", "budget": 25}, idempotency_key="proposal-approval")
            decision = persistence.record_approval(context, decision_proposal["id"], revision=2, payload={"budget": 25, "title": "v2"}, actor_id="approver-1", decision="approved", reason="reviewed", idempotency_key="approval-once")
            repeated = persistence.record_approval(context, decision_proposal["id"], revision=2, payload={"title": "v2", "budget": 25}, actor_id="approver-1", decision="approved", reason="reviewed", idempotency_key="approval-once")
            assert repeated["id"] == decision["id"] and decision["payload_hash"]
            assert persistence.list_approvals(other_context) == []
            with pytest.raises(ConflictError):
                persistence.record_approval(context, decision_proposal["id"], revision=2, payload={"title": "changed", "budget": 25}, actor_id="approver-1", decision="approved", idempotency_key="approval-once")
            execution = persistence.prepare_execution(context, proposal_id=decision_proposal["id"], revision=2, payload={"title": "v2", "budget": 25}, idempotency_key="execution-once")
            assert execution["status"] == "prepared" and execution["mode"] == "assisted"
            sent = persistence.send_execution(context, execution["id"], expected_version=1, idempotency_key="send-once")
            assert sent["status"] == "sent_assisted" and sent["version"] == 2
            assert persistence.send_execution(context, execution["id"], expected_version=1, idempotency_key="send-once")["id"] == execution["id"]
            unknown = persistence.reconcile_execution(context, execution["id"], expected_version=2, outcome="unknown", verification={"source": "fixture"})
            assert unknown["status"] == "unknown" and unknown["confirmed_at"] is None
            confirmed = persistence.reconcile_execution(context, execution["id"], expected_version=3, outcome="confirmed", external_reference="fixture-ref", verification={"applied": True})
            assert confirmed["status"] == "confirmed" and confirmed["external_reference"] == "fixture-ref"
            assert persistence.list_executions(other_context) == []
            pending_execution = persistence.prepare_execution(context, proposal_id=decision_proposal["id"], revision=2, payload={"title": "v2", "budget": 25}, idempotency_key="execution-pending")
            assert pending_execution["pause_generation"] == 0
            requested_pause = persistence.request_pause(context, actor_id="manager-1", reason="Review external action")
            assert requested_pause["status"] == "requested" and requested_pause["version"] == 2
            confirmed_pause = persistence.confirm_pause(context, actor_id="manager-1", expected_version=requested_pause["version"])
            assert confirmed_pause["status"] == "paused" and confirmed_pause["generation"] == 1
            with pytest.raises(DomainError, match="pausa"):
                persistence.prepare_execution(context, proposal_id=decision_proposal["id"], revision=2, payload={"title": "v2", "budget": 25}, idempotency_key="execution-after-pause")
            with pytest.raises(DomainError, match="pausa"):
                persistence.send_execution(context, pending_execution["id"], expected_version=1, idempotency_key="send-after-pause")
            resumed_pause = persistence.resume_pause(context, actor_id="manager-1", expected_version=confirmed_pause["version"])
            assert resumed_pause["status"] == "running" and resumed_pause["generation"] == 2
            with pytest.raises(DomainError, match="barreira"):
                persistence.send_execution(context, pending_execution["id"], expected_version=1, idempotency_key="send-after-resume")
            exported = persistence.create_export(context, kind="executions", payload={"items": persistence.list_executions(context), "coverage": "complete"}, actor_id="operator", idempotency_key="export-once")
            assert exported["kind"] == "executions" and exported["checksum"]
            assert persistence.create_export(context, kind="executions", payload={"items": persistence.list_executions(context), "coverage": "complete"}, actor_id="operator", idempotency_key="export-once")["id"] == exported["id"]
            listed_exports = persistence.list_exports(context, kind="executions")
            assert listed_exports["items"][0]["id"] == exported["id"]
            assert persistence.list_exports(other_context, kind="executions")["items"] == []
            with pytest.raises(DomainError, match="limite"):
                persistence.list_exports(context, kind="executions", limit=101)
            with pytest.raises(DomainError, match="Cursor"):
                persistence.list_exports(context, kind="executions", cursor=-1)
            second_export = persistence.create_export(
                context, kind="executions", payload={"items": [], "coverage": "partial"},
                actor_id="operator", idempotency_key="export-two")
            first_export_page = persistence.list_exports(context, kind="executions", limit=1)
            assert first_export_page["total"] == 2 and first_export_page["next_cursor"] is not None
            second_export_page = persistence.list_exports(
                context, kind="executions", limit=1, cursor=first_export_page["next_cursor"])
            assert second_export_page["items"] and second_export_page["next_cursor"] is None
            assert {first_export_page["items"][0]["id"], second_export_page["items"][0]["id"]} == {exported["id"], second_export["id"]}
            assert persistence.get_export(context, exported["id"])["id"] == exported["id"]
            assert persistence.get_export(other_context, exported["id"]) is None
            with persistence._scoped(context) as cur:
                cur.execute("UPDATE custom_amazonrobot.export_jobs SET expires_at=now()-interval '1 second' WHERE id=%s", (exported["id"],))
            with pytest.raises(DomainError, match="expirou"):
                persistence.get_export(context, exported["id"])
            revoked = persistence.revoke_approval(context, decision_proposal["id"], revision=2, actor_id="manager-1", reason="policy changed", idempotency_key="revoke-once")
            assert revoked["decision"] == "revoked"
            assert [item["decision"] for item in persistence.list_approvals(context, proposal_id=decision_proposal["id"])] == ["approved", "revoked"]
            snapshot = persistence.dashboard_snapshot(context)
            assert {item["id"] for item in snapshot["products"]} == {item["id"] for item in persistence.list_products(context)}
            assert {item["id"] for item in snapshot["cases"]} == {item["id"] for item in persistence.list_cases(context)}
            assert {item["id"] for item in snapshot["tasks"]} == {item["id"] for item in persistence.list_tasks(context)}
            assert {item["id"] for item in snapshot["proposals"]} == {item["id"] for item in persistence.list_proposals(context)}
            assert {item["id"] for item in snapshot["evidences"]} == {item["id"] for item in persistence.list_evidences(context)}
            assert all(item["archived"] is False for item in snapshot["products"])
            assert persistence.dashboard_snapshot(other_context) == {"products": [], "cases": [], "tasks": [], "proposals": [], "evidences": []}
            event = persistence.append_audit(context, actor_id="test-user", actor_type="human", action="create", object_type="product", object_id=first["id"], result="allowed", correlation_id="roundtrip")
            assert event["correlation_id"] == "roundtrip"
            assert len(persistence.list_audit(context, correlation_id="roundtrip")) == 1
            assert persistence.list_audit(other_context, correlation_id="roundtrip") == []
            persistence.append_audit(context, actor_id="test-user", actor_type="human", action="update", object_type="product", object_id=first["id"], result="allowed", correlation_id="roundtrip-2")
            page = persistence.list_audit_page(context, limit=1, result="allowed", object_type="product")
            assert len(page["items"]) == 1 and page["next_cursor"] and page["coverage"] == "complete"
            object_page = persistence.list_audit_page(context, limit=10, object_type="product", object_id=first["id"])
            assert object_page["items"] and all(item["object_id"] == first["id"] for item in object_page["items"])
            second_page = persistence.list_audit_page(context, limit=1, result="allowed", object_type="product", cursor=page["next_cursor"])
            assert len(second_page["items"]) == 1 and second_page["next_cursor"] is None
            with pytest.raises(DomainError, match="Cursor"):
                persistence.list_audit_page(context, limit=1, result="denied", object_type="product", cursor=page["next_cursor"])
            with pytest.raises(DomainError, match="limite"):
                persistence.list_audit_page(context, limit=101)
            assert persistence.list_audit_page(other_context, limit=1)["items"] == []
            assert evidence["checksum"] == "fixture-checksum"
            assert proposal["revision"] == 1
    finally:
        with PostgresPersistence(dsn) as cleanup:
            cleanup_contexts = [context] + locals().get("concurrent_contexts", [])
            for cleanup_context in cleanup_contexts:
                with cleanup._scoped(cleanup_context) as cur:
                    for table in ("audit_events", "idempotency_keys", "external_snapshots", "export_jobs", "executions", "pause_barriers", "approval_decisions", "proposals", "evidences", "tasks", "cases", "products"):
                        cur.execute(f"DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s", (cleanup_context["operation_id"],))


@pytest.mark.integration
def test_postgres_connection_timeouts_and_reconnect_after_closed_connection():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL is not configured")
    persistence = PostgresPersistence(dsn)
    try:
        with persistence:
            assert persistence.health()
            with persistence.conn.cursor() as cur:
                cur.execute("SHOW statement_timeout")
                assert cur.fetchone()["statement_timeout"] in {f"{STATEMENT_TIMEOUT_MS}ms", "15s"}
                cur.execute("SHOW lock_timeout")
                assert cur.fetchone()["lock_timeout"] in {f"{LOCK_TIMEOUT_MS}ms", "5s"}
            original = persistence.conn
            original.close()
            assert persistence.health()
            assert persistence.conn is not original
    finally:
        persistence.close()


@pytest.mark.integration
def test_agent_queue_claim_waits_for_orchestrator_dependencies():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL is not configured")
    context = {"operation_id": f"queue-dependency-{uuid4()}", "account_id": "queue-account", "marketplace_id": "queue-marketplace"}
    case_id = str(uuid4())
    persistence = PostgresPersistence(dsn)
    try:
        with persistence:
            persistence.migrate()
            first = persistence.enqueue_agent_job(
                context, specialty="health", payload={"orchestrator_task_id": "task-1"},
                case_id=case_id,
                idempotency_key="queue-task-1",
            )
            second = persistence.enqueue_agent_job(
                context, specialty="catalog", payload={"orchestrator_task_id": "task-2", "depends_on": ["task-1"]},
                case_id=case_id,
                idempotency_key="queue-task-2",
            )
            claimed = persistence.claim_next_agent_job(context)
            assert claimed["id"] == first["id"]
            completed = persistence.update_agent_job(
                context, first["id"], expected_version=claimed["version"], status="completed", completed=True,
            )
            assert completed["status"] == "completed"
            next_claim = persistence.claim_next_agent_job(context)
            assert next_claim["id"] == second["id"]
    finally:
        with PostgresPersistence(dsn) as cleanup:
            with cleanup._scoped(context) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.agent_jobs WHERE operation_id=%s", (context["operation_id"],))
        persistence.close()


@pytest.mark.integration
def test_task_persistence_rejects_unknown_and_cyclic_dependencies():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL is not configured")
    scope = {"operation_id": f"task-dag-{uuid4()}", "account_id": "task-account", "marketplace_id": "task-marketplace"}
    persistence = PostgresPersistence(dsn)
    case_id = None
    try:
        with persistence:
            persistence.migrate()
            case = persistence.create_case(scope, report="DAG validation", hypothesis="Dependencies must be valid")
            case_id = case["id"]
            with pytest.raises(DomainError, match="Dependência"):
                persistence.create_task(scope, case_id=case_id, title="Unknown", assignee="operator", criterion="review", depends_on=[str(uuid4())])
            a_id, b_id = uuid4(), uuid4()
            with pytest.raises(DomainError, match="ciclo"):
                persistence.ensure_tasks(scope, case_id=case_id, tasks=[
                    {"id": str(a_id), "title": "A", "assignee": "operator", "criterion": "review", "depends_on": [str(b_id)]},
                    {"id": str(b_id), "title": "B", "assignee": "operator", "criterion": "review", "depends_on": [str(a_id)]},
                ])
    finally:
        with PostgresPersistence(dsn) as cleanup:
            with cleanup._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.tasks WHERE operation_id=%s", (scope["operation_id"],))
                cur.execute("DELETE FROM custom_amazonrobot.cases WHERE operation_id=%s", (scope["operation_id"],))
        persistence.close()


@pytest.mark.integration
def test_postgres_connection_replaces_a_broken_connection_without_retrying_work():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL is not configured")

    class BrokenConnection:
        closed = False
        broken = True
        def close(self):
            self.closed = True

    persistence = PostgresPersistence(dsn, connection=BrokenConnection())
    try:
        persistence.connect()
        assert persistence.health()
    finally:
        persistence.close()
