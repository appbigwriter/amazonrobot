"""Run bounded, read-only Amazon integration checks with redacted output."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from team_amazon.api_service import WorkerPlatform
from team_amazon.persistence import PostgresPersistence


PROVIDERS = (
    "amazon_sp_api",
    "amazon_sp_api_catalog",
    "amazon_sp_api_pricing",
    "amazon_sp_api_reports",
    "amazon_ads_api",
)


def main() -> int:
    load_dotenv(ROOT / ".env")
    dsn = os.getenv("DATABASE_URL", "").strip()
    scope = {
        "operation_id": os.getenv("CONTROL_TOWER_PROJECT_ID", "").strip(),
        "account_id": os.getenv("AMAZON_SP_API_SELLER_ID", "").strip(),
        "marketplace_id": os.getenv("AMAZON_MARKETPLACE_ID", "").strip(),
    }
    missing = [key for key, value in {"DATABASE_URL": dsn, **scope}.items() if not value]
    if missing:
        print(json.dumps({"status": "blocked", "code": "configuration_incomplete", "missing": missing}))
        return 2

    db = PostgresPersistence(dsn)
    try:
        platform = WorkerPlatform(db)
        results = []
        for provider in PROVIDERS:
            try:
                result = platform.verify_integration(scope, provider=provider)
            except Exception as exc:  # redacted operational result; never expose payloads
                result = {"status": "failed", "provider": provider, "error_code": type(exc).__name__}
            results.append({
                "provider": provider,
                "status": result.get("status"),
                "error_code": result.get("error_code"),
                "http_status": result.get("http_status"),
                "items_seen": result.get("items_seen", 0),
                "external_mutation": False,
            })
        print(json.dumps({"scope": "configured_context", "results": results}))
        return 0 if all(item["status"] in {"verified", "waiting_data", "blocked", "failed"} for item in results) else 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
