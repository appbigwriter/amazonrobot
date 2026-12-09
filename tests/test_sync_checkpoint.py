from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest

from team_amazon.contracts import DomainError
from team_amazon.persistence import PostgresPersistence


def _dsn() -> str | None:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    env_file = Path(__file__).parents[1] / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("DATABASE_URL="):
                return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


@pytest.mark.integration
def test_checkpoint_is_scoped_and_failure_preserves_cursor():
    dsn = _dsn()
    if not dsn:
        pytest.skip("DATABASE_URL is not configured")
    operation_id = f"checkpoint-test-{uuid4()}"
    context = {"operation_id": operation_id, "account_id": "checkpoint-account", "marketplace_id": "checkpoint-marketplace"}
    other = {**context, "account_id": "other-account"}
    persistence = PostgresPersistence(dsn)
    try:
        with persistence:
            persistence.migrate()
            assert persistence.get_checkpoint(context, "amazon") is None
            partial = persistence.save_checkpoint(context, "amazon", next_token="opaque-page-2", status="partial", items_seen=20)
            assert partial["next_token"] == "opaque-page-2"
            failed = persistence.save_checkpoint(context, "amazon", next_token=None, status="failed", items_seen=20, last_error_code="timeout")
            assert failed["next_token"] == "opaque-page-2"
            assert failed["last_error_code"] == "timeout"
            assert persistence.get_checkpoint(other, "amazon") is None
            with pytest.raises(DomainError):
                persistence.save_checkpoint(context, "amazon", next_token=None, status="invalid", items_seen=20)
            completed = persistence.save_checkpoint(context, "amazon", next_token=None, status="completed", items_seen=35)
            assert completed["next_token"] is None
    finally:
        with PostgresPersistence(dsn) as cleanup:
            with cleanup._scoped(context) as cur:
                cur.execute("DELETE FROM custom_amazonrobot.sync_checkpoints WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s", (operation_id, context["account_id"], context["marketplace_id"]))

