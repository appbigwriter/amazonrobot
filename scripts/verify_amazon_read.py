"""Run a redacted, read-only Listings Items verification from the local environment."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from team_amazon.amazon_read import AmazonReadClient, AmazonReadError, AmazonSettings


def main() -> int:
    load_dotenv(ROOT / ".env")
    try:
        settings = AmazonSettings.from_env(os.environ)
        client = AmazonReadClient(settings)
    except AmazonReadError as exc:
        print(json.dumps({"status": "blocked", "code": exc.code, "http_status": exc.status}))
        return 2

    try:
        page = client.search_listings()
        print(json.dumps({
            "status": "verified",
            "items_seen": len(page.get("items", [])),
            "has_more": bool(page.get("nextToken")),
            "external_mutation": False,
        }))
        return 0
    except AmazonReadError as exc:
        print(json.dumps({
            "status": "failed",
            "code": exc.code,
            "http_status": exc.status,
            "external_mutation": False,
        }))
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
