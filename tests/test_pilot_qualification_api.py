from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    return cfg.get("DATABASE_URL") or os.environ.get("DATABASE_URL")


@pytest.mark.integration
def test_pilot_qualification_is_context_bound_and_fail_closed():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": "pilot-gate-" + str(uuid4()), "account_id": "pilot-account", "marketplace_id": "pilot-market"}
    token = "pilot-gate-token"
    os.environ.update({"DATABASE_URL": dsn, "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
        "AMAZON_SP_API_SELLER_ID": scope["account_id"], "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
        "AUTHORITY_REVIEWER_TOKEN": token, "AUTHORITY_REVIEWER_OPERATIONS": scope["operation_id"],
        "AUTHORITY_REVIEWER_ACCOUNTS": scope["account_id"], "AUTHORITY_REVIEWER_MARKETPLACES": scope["marketplace_id"]})
    db = PostgresPersistence(dsn)
    now = datetime.now(timezone.utc)
    try:
        with db:
            db.migrate()
            evidence = db.create_evidence(scope, source_type="manual:qualification", source_ref="pilot-checklist",
                checksum="c" * 64, classification="release", observed_at=now, collected_at=now, metadata={})
        with TestClient(create_app(WorkerPlatform(db))) as client:
            headers = {"Authorization": f"Bearer {token}"}
            payload = {"context": scope, "isolation_verified": True, "access_denial_verified": True,
                "secret_redaction_verified": True, "audit_verified": True, "restore_verified": True,
                "external_actions_unknown": False, "evidence_refs": [evidence["id"]]}
            allowed = client.post("/api/pilot/qualify", json=payload, headers=headers)
            assert allowed.status_code == 200, allowed.text
            assert allowed.json()["release_decision"] == "pilot_allowed"
            blocked = client.post("/api/pilot/qualify", json={**payload, "restore_verified": False,
                "external_actions_unknown": True}, headers=headers)
            assert blocked.status_code == 200 and blocked.json()["status"] == "blocked"
            missing = client.post("/api/pilot/qualify", json={**payload, "evidence_refs": [str(uuid4())]}, headers=headers)
            assert missing.status_code == 200 and missing.json()["status"] == "blocked"
            assert "evidence_scope_denied" in missing.json()["blockers"]
    finally:
        with db:
            with db._scoped(scope) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
                cur.execute("DELETE FROM custom_amazonrobot.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (scope["operation_id"], scope["account_id"], scope["marketplace_id"]))
        db.close()
