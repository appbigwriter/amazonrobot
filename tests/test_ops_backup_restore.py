from __future__ import annotations

import os
import subprocess
import json
from pathlib import Path

import pytest


@pytest.mark.ops
def test_restore_script_fails_closed_when_external_state_is_unknown():
    """The restore gate must stop before touching a dump or database."""
    script = Path(__file__).resolve().parents[1] / "scripts" / "ops_backup_restore.ps1"
    env = os.environ.copy()
    env["DATABASE_URL"] = "postgresql://redacted.invalid/never-connect"
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(script),
         "-Action", "restore-dry-run", "-DumpFile", str(script.with_suffix(".missing.dump")),
         "-ExternalActionsUnknown"],
        env=env, capture_output=True, text=True, timeout=20,
    )
    combined = f"{result.stdout}\n{result.stderr}"
    assert result.returncode != 0
    assert "RESTORE_BLOCKED" in combined
    assert "never-connect" not in combined


@pytest.mark.ops
def test_ephemeral_postgres_backup_restore_roundtrip():
    """Run the real pg_dump/pg_restore path in a disposable container."""
    if subprocess.run(["docker", "version"], capture_output=True, timeout=20).returncode != 0:
        pytest.skip("Docker daemon unavailable")
    script = Path(__file__).resolve().parents[1] / "scripts" / "ops_backup_restore_docker.ps1"
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(script), "-ApplyProjectMigrations"],
        capture_output=True, text=True, timeout=90,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout.strip().splitlines()[-1])
    assert report["status"] == "consistent"
    assert report["backup"] == "validated"
    assert report["restore"] == "consistent"
    assert report["external_actions_replayed"] is False
    assert report["marker"] == "ops-restore-ok"
    assert report["elapsed_seconds"] >= 0
