"""Immutable, context-bound proposal revision persistence."""

from __future__ import annotations

import os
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
def test_proposal_revision_links_predecessor_and_rejects_stale_context():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "proposal-revision-" + str(uuid4()), "account_id": "proposal-account", "marketplace_id": "proposal-market"}
    foreign = {**scope, "account_id": "foreign-account"}
    db = PostgresPersistence(dsn)
    try:
        with db:
            db.migrate()
            case = db.create_case(scope, report="listing review", hypothesis="facts", idempotency_key="case")
            original = db.create_proposal(scope, case_id=case["id"], offer_ref="product-1", revision=1, payload={"title": "Original"}, idempotency_key="proposal")
            revised = db.create_proposal_revision(scope, original["id"], expected_revision=1, payload={"title": "Updated", "bullet_points": ["fact"]}, idempotency_key="revision")
            assert revised["revision"] == 2 and revised["supersedes_id"] == original["id"] and len(revised["payload_hash"]) == 64
            repeated = db.create_proposal_revision(scope, original["id"], expected_revision=1, payload={"title": "Different"}, idempotency_key="revision")
            assert repeated["id"] == revised["id"]
            with pytest.raises(ConflictError, match="alterada"):
                db.create_proposal_revision(scope, original["id"], expected_revision=1, payload={"title": "Stale"}, idempotency_key="revision-stale")
            with pytest.raises(DomainError, match="contexto"):
                db.create_proposal_revision(foreign, original["id"], expected_revision=1, payload={"title": "Foreign"}, idempotency_key="foreign")
            revisions = db.list_proposals(scope)
            assert {item["revision"] for item in revisions} == {1, 2}
            assert next(item for item in revisions if item["revision"] == 2)["supersedes_id"] == original["id"]
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.approval_decisions WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.proposals WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.cases WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
