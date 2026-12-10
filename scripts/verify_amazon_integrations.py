"""Run bounded, read-only Amazon integration checks with redacted output."""

from __future__ import annotations

import json
import os
import sys
import argparse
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


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa sondagens read-only e redigidas das integrações Amazon."
    )
    parser.add_argument(
        "--enable-catalog",
        action="store_true",
        help="habilita Catalog somente neste processo (não altera o .env)",
    )
    parser.add_argument(
        "--enable-pricing",
        action="store_true",
        help="habilita Pricing somente neste processo (não altera o .env)",
    )
    parser.add_argument(
        "--enable-reports",
        action="store_true",
        help="habilita Reports somente neste processo (não altera o .env)",
    )
    parser.add_argument(
        "--report-type",
        help="tipo de relatório SP-API para a sondagem de Reports",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="formata o JSON de saída para leitura humana",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    load_dotenv(ROOT / ".env")
    # These are explicit, process-local read-only opt-ins. They intentionally
    # never persist values back to .env or enable any write capability.
    if args.enable_catalog:
        os.environ["AMAZON_SP_API_CATALOG_ENABLED"] = "true"
    if args.enable_pricing:
        os.environ["AMAZON_SP_API_PRICING_ENABLED"] = "true"
    if args.enable_reports:
        os.environ["AMAZON_SP_API_REPORTS_ENABLED"] = "true"
    if args.report_type:
        os.environ["AMAZON_SP_API_REPORT_TYPE"] = args.report_type.strip()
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
            summary = {
                "provider": provider,
                "status": result.get("status"),
                "error_code": result.get("error_code"),
                "http_status": result.get("http_status"),
                "items_seen": result.get("items_seen", 0),
                "external_mutation": False,
            }
            if result.get("resolution_hint"):
                summary["resolution_hint"] = result["resolution_hint"]
            results.append(summary)
        print(json.dumps({"scope": "configured_context", "results": results}, indent=2 if args.pretty else None))
        return 0 if all(item["status"] in {"verified", "waiting_data", "blocked", "failed"} for item in results) else 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
