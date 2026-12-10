"""Safe deployment preflight for API/worker environments.

The command reports variable names and capability states only; it never prints
secret values. It is intended for Easypanel console checks before a deploy.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


READ_REQUIRED = (
    "DATABASE_URL", "CONTROL_TOWER_SCHEMA_NAME", "CONTROL_TOWER_PROJECT_ID",
    "AMAZON_SP_API_CLIENT_ID", "AMAZON_SP_API_CLIENT_SECRET",
    "AMAZON_SP_API_REFRESH_TOKEN", "AMAZON_SP_API_SELLER_ID", "AMAZON_MARKETPLACE_ID",
)
WRITE_REQUIRED = (
    "AMAZON_SP_API_AWS_ACCESS_KEY", "AMAZON_SP_API_AWS_SECRET_KEY",
)
AUTHORITY_KEYS = ("AUTHORITY_ADMIN_TOKEN", "AUTHORITY_OPERATOR_TOKEN", "AUTHORITY_VIEWER_TOKEN")
ADS_REQUIRED = ("AMAZON_ADS_CLIENT_ID", "AMAZON_ADS_CLIENT_SECRET", "AMAZON_ADS_REFRESH_TOKEN", "AMAZON_ADS_PROFILE_ID")


def _present(environ: Mapping[str, str], name: str) -> bool:
    return bool(str(environ.get(name, "")).strip())


def _read_opt_in(environ: Mapping[str, str], specific_key: str, combined_key: str) -> bool:
    specific = str(environ.get(specific_key, "")).strip()
    if specific:
        return specific.lower() == "true"
    return str(environ.get(combined_key, "")).strip().lower() == "true"


def assess_environment(environ: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Return a redacted readiness report for the Team Amazon service."""
    env = environ or os.environ
    missing_read = [name for name in READ_REQUIRED if not _present(env, name)]
    missing_auth = [] if any(_present(env, name) for name in AUTHORITY_KEYS) else list(AUTHORITY_KEYS)
    write_enabled = str(env.get("AMAZON_SP_API_WRITE_ENABLED", "")).strip().lower() == "true"
    missing_write = [name for name in WRITE_REQUIRED if not _present(env, name)] if write_enabled else []
    llm_enabled = str(env.get("TEAM_AMAZON_AGENT_LLM_ENABLED", "")).strip().lower() == "true"
    llm_configured = _present(env, "OPENAI_API_KEY")
    llm_cost_configured = _present(env, "TEAM_AMAZON_LLM_INPUT_USD_PER_1K") and _present(env, "TEAM_AMAZON_LLM_OUTPUT_USD_PER_1K")
    amazon_read_ready = not missing_read
    ads_missing = [name for name in ADS_REQUIRED if not _present(env, name)]
    catalog_enabled = _read_opt_in(env, "AMAZON_SP_API_CATALOG_ENABLED", "AMAZON_SP_API_CATALOG_PRICING_ENABLED")
    pricing_enabled = _read_opt_in(env, "AMAZON_SP_API_PRICING_ENABLED", "AMAZON_SP_API_CATALOG_PRICING_ENABLED")
    reports_enabled = str(env.get("AMAZON_SP_API_REPORTS_ENABLED", "")).strip().lower() == "true"
    report_type_configured = _present(env, "AMAZON_SP_API_REPORT_TYPE")
    ads_enabled = str(env.get("AMAZON_ADS_SYNC_ENABLED", "")).strip().lower() == "true"
    capabilities = {
        "amazon_sp_api": {"status": "ready" if amazon_read_ready else "missing", "read": amazon_read_ready},
        "catalog": {"status": "ready" if catalog_enabled and amazon_read_ready else ("disabled" if not catalog_enabled else "missing"), "enabled": catalog_enabled},
        "pricing": {"status": "ready" if pricing_enabled and amazon_read_ready else ("disabled" if not pricing_enabled else "missing"), "enabled": pricing_enabled},
        "reports": {"status": "ready" if reports_enabled and amazon_read_ready and report_type_configured else ("disabled" if not reports_enabled else "missing"), "enabled": reports_enabled, "missing": [] if report_type_configured else ["AMAZON_SP_API_REPORT_TYPE"]},
        "ads": {"status": "ready" if ads_enabled and not ads_missing else ("disabled" if not ads_enabled else "missing"), "enabled": ads_enabled, "missing": ads_missing},
        "write": {"status": "ready" if write_enabled and not missing_write else ("disabled" if not write_enabled else "missing"), "enabled": write_enabled},
    }
    if missing_read:
        status = "blocked_read"
    elif write_enabled and missing_write:
        status = "ready_read_write_blocked"
    else:
        status = "ready_controlled_write" if write_enabled else "ready_read_only"
    return {
        "status": status,
        "missing_read": missing_read,
        "missing_authority": missing_auth,
        "write_enabled_by_policy": write_enabled,
        "missing_write": missing_write,
        "secrets_exposed": False,
        "next_actions": (["configure_read_environment"] if missing_read else [])
            + (["configure_authority_token"] if missing_auth else [])
            + (["configure_aws_sigv4_keys"] if missing_write else [])
            + (["configure_llm_provider"] if llm_enabled and not llm_configured else [])
            + (["configure_llm_cost_rates"] if llm_enabled and not llm_cost_configured else [])
            + (["enable_amazon_catalog_read"] if amazon_read_ready and not catalog_enabled else [])
            + (["enable_amazon_pricing_read"] if amazon_read_ready and not pricing_enabled else [])
            + (["enable_amazon_reports_read"] if amazon_read_ready and not reports_enabled else [])
            + (["configure_amazon_report_type"] if reports_enabled and not report_type_configured else [])
            + (["configure_amazon_ads_credentials"] if ads_missing else [])
            + (["verify_capabilities_and_request_approval"] if status == "ready_controlled_write" else []),
        "llm_enabled_by_policy": llm_enabled,
        "llm_configured": llm_configured,
        "llm_cost_pricing_configured": llm_cost_configured,
        "capabilities": capabilities,
    }


def main() -> int:
    # Local CLI convenience only: Easypanel/systemd should inject variables
    # directly. Existing process variables always win and values are never
    # included in the report.
    load_dotenv(Path.cwd() / ".env", override=False)
    print(json.dumps(assess_environment(), ensure_ascii=False, sort_keys=True))
    return 0 if assess_environment()["status"] != "blocked_read" else 1


if __name__ == "__main__":
    raise SystemExit(main())
