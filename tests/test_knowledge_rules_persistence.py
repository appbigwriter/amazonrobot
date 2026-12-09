"""PostgreSQL contract tests for contextual, versioned knowledge rules."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from team_amazon.contracts import ConflictError, DomainError
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    env_file = Path(__file__).parents[1] / ".env"
    if not env_file.exists():
        return None
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


@pytest.mark.integration
def test_knowledge_rules_are_contextual_versioned_and_idempotent():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "rules-test-" + str(uuid4()), "account_id": "rules-account", "marketplace_id": "rules-market"}
    foreign = {**scope, "account_id": "foreign-account"}
    db = PostgresPersistence(dsn)
    now = datetime.now(timezone.utc)
    try:
        with db:
            db.migrate()
            draft = db.create_knowledge_rule(scope, rule_ref="unbacked-summary", source_ref=None,
                source_kind="inference", consulted_at=now, scope={"marketplace_ids": [scope["marketplace_id"]]},
                status="reviewed", summary="Unverified summary", actor_id="operator")
            assert draft["status"] == "draft"
            first = db.create_knowledge_rule(scope, rule_ref="regional-returns", source_ref="doc-1",
                source_kind="official", consulted_at=now, scope={"marketplace_ids": [scope["marketplace_id"]], "categories": ["HOME"]},
                status="reviewed", summary="Keep the category exception.", support_refs=["evidence-1"],
                affected_decisions=["case-1"], idempotency_key="rule-once", actor_id="operator")
            repeated = db.create_knowledge_rule(scope, rule_ref="regional-returns", source_ref="changed",
                source_kind="official", consulted_at=now, scope={}, status="reviewed", summary="Changed",
                support_refs=["other"], idempotency_key="rule-once", actor_id="operator")
            assert repeated["id"] == first["id"]
            assert db.get_knowledge_rule(foreign, first["id"]) is None
            assert db.list_knowledge_rules(foreign) == []
            case = db.create_case(scope, report="Rule review", hypothesis="Re-evaluate affected decision", idempotency_key="rule-case")
            second = db.create_knowledge_rule_revision(scope, first["id"], expected_revision=1,
                source_ref="doc-2", source_kind="official", consulted_at=now,
                scope={"marketplace_ids": [scope["marketplace_id"]]}, status="reviewed",
                summary="Updated exception.", support_refs=["evidence-2"],
                affected_decisions=[case["id"], "case-2"], idempotency_key="rule-revision-2", actor_id="operator")
            assert second["revision"] == 2 and second["supersedes_id"] == first["id"]
            assert second["reassessment_required"] is True
            assert len(second["reassessment_task_ids"]) == 1
            tasks = db.list_tasks(scope, case_id=case["id"])
            assert len(tasks) == 1 and tasks[0]["status"] == "todo"
            history = db.list_knowledge_rules(scope, rule_ref="regional-returns", latest_only=False)
            assert [item["revision"] for item in history] == [1, 2]
            assert history[0]["status"] == "stale"
            with pytest.raises(ConflictError):
                db.create_knowledge_rule_revision(scope, first["id"], expected_revision=1,
                    source_ref="doc-3", source_kind="official", consulted_at=now, scope={},
                    status="reviewed", summary="Stale write", support_refs=["evidence-3"], actor_id="operator")
            retired = db.retire_knowledge_rule(scope, second["id"], expected_revision=2, actor_id="operator")
            assert retired["status"] == "retired"
            assert db.list_knowledge_rules(scope, status="reviewed") == []
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.knowledge_rules WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.tasks WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.cases WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
