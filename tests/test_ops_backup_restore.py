from __future__ import annotations

import os
import subprocess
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
