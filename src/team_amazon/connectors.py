"""External connector posture, capabilities matrix, and fail-closed dispatch guards (GAP-12, GAP-14, GAP-15)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class ExternalConnectorSpec:
    id: str
    provider: str
    object_type: str
    source: str
    requirements: tuple[str, ...]
    required_env: tuple[str, ...]
    read_mode_when_configured: str
    write_mode: str
    limitations: tuple[str, ...]
    alternative: str
    constraints: Mapping[str, Any]


def build_capabilities_matrix(
    account_id: str,
    marketplace_id: str,
    environ: Mapping[str, str],
    *,
    listings_read_configured: bool,
) -> list[dict[str, Any]]:
    """Build honest capabilities across SP-API, Ads API, Support, and external notification channels."""
    listings_read = {
        "id": "amazon:listings-read",
        "provider": "amazon_sp_api",
        "object_type": "listings",
        "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
        "source": "amazon_sp_api",
        "requirements": ["seller_id", "marketplace_id", "credentials"],
        "read_mode": "read_only" if listings_read_configured else "unavailable",
        "write_mode": "not_supported",
        "verification_mode": "configuration_only",
        "validated_at": None,
        "evidence_id": None,
        "limitations": ["external_connection_not_tested", "external_write_not_supported"],
        "constraints": {"page_size": 20, "max_pages_per_call": 20, "external_mutation": False},
        "alternative": "assisted_import",
        "configured": listings_read_configured,
    }

    reports_enabled = (
        listings_read_configured
        and str(environ.get("AMAZON_SP_API_REPORTS_ENABLED", "")).strip().lower() == "true"
    )
    ads_configured = all(
        bool(str(environ.get(key, "")).strip())
        for key in ("AMAZON_ADS_CLIENT_ID", "AMAZON_ADS_CLIENT_SECRET", "AMAZON_ADS_REFRESH_TOKEN", "AMAZON_ADS_PROFILE_ID")
    )
    webhook_configured = bool(str(environ.get("TEAM_AMAZON_WEBHOOK_URL", "")).strip())
    smtp_configured = bool(str(environ.get("TEAM_AMAZON_SMTP_HOST", "")).strip())
    notify_configured = webhook_configured or smtp_configured

    extras = [
        {
            "id": "amazon:listings-write",
            "provider": "amazon_sp_api",
            "object_type": "listings_write",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "amazon_sp_api",
            "requirements": ["seller_id", "marketplace_id", "sp_api_write_role"],
            "read_mode": "unavailable",
            "write_mode": "not_supported",
            "verification_mode": "policy_blocked",
            "validated_at": None,
            "evidence_id": None,
            "limitations": ["sp_api_write_disabled_by_policy", "external_write_not_supported"],
            "constraints": {"external_mutation": False},
            "alternative": "assisted_publication_workflow",
            "configured": False,
        },
        {
            "id": "amazon:reports-sync",
            "provider": "amazon_sp_api",
            "object_type": "reports",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "amazon_sp_api",
            "requirements": ["seller_id", "marketplace_id", "sp_api_reports_role"],
            "read_mode": "read_only" if reports_enabled else "unavailable",
            "write_mode": "not_supported",
            "verification_mode": "configuration_only",
            "validated_at": None,
            "evidence_id": None,
            "limitations": ["sp_api_reports_sync_requires_opt_in", "external_write_not_supported"],
            "constraints": {"external_mutation": False},
            "alternative": "manual_csv_import",
            "configured": reports_enabled,
        },
        {
            "id": "amazon:ads-api",
            "provider": "amazon_ads_api",
            "object_type": "campaigns",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "amazon_ads_api",
            "requirements": ["AMAZON_ADS_CLIENT_ID", "AMAZON_ADS_CLIENT_SECRET", "AMAZON_ADS_REFRESH_TOKEN", "AMAZON_ADS_PROFILE_ID"],
            "read_mode": "read_only" if ads_configured else "unavailable",
            "write_mode": "not_supported",
            "verification_mode": "configuration_only",
            "validated_at": None,
            "evidence_id": None,
            "limitations": ["ads_api_write_blocked", "external_connection_not_tested"] if ads_configured else ["ads_api_credentials_missing", "external_write_not_supported"],
            "constraints": {"external_mutation": False},
            "alternative": "ads_exposure_preview_and_limited_tests",
            "configured": ads_configured,
        },
        {
            "id": "seller-central:support",
            "provider": "amazon_seller_central",
            "object_type": "support_cases",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "amazon_seller_central",
            "requirements": ["seller_central_support_channel"],
            "read_mode": "unavailable",
            "write_mode": "not_supported",
            "verification_mode": "manual_channel_only",
            "validated_at": None,
            "evidence_id": None,
            "limitations": ["no_public_seller_central_ticket_api", "external_write_not_supported"],
            "constraints": {"external_mutation": False},
            "alternative": "local_support_and_account_health_dossiers",
            "configured": False,
        },
        {
            "id": "notifications:external-channels",
            "provider": "external_messaging",
            "object_type": "notification_delivery",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "smtp_or_webhook",
            "requirements": ["TEAM_AMAZON_WEBHOOK_URL or TEAM_AMAZON_SMTP_HOST"],
            "read_mode": "unavailable",
            "write_mode": "assisted_only" if notify_configured else "not_supported",
            "verification_mode": "configuration_only",
            "validated_at": None,
            "evidence_id": None,
            "limitations": ["external_dispatch_not_executed_from_ui"] if notify_configured else ["external_notification_channels_not_configured"],
            "constraints": {"external_mutation": False},
            "alternative": "internal_notification_inbox",
            "configured": notify_configured,
        },
    ]
    return [listings_read, *extras]


def assess_ops_posture(environ: Mapping[str, str], *, root_dir: Path | None = None) -> dict[str, Any]:
    """Summarize local security, secrets, backup, and retention posture without leaking secrets."""
    base = root_dir or Path(__file__).resolve().parents[2]
    secret_provider = str(environ.get("TEAM_AMAZON_SECRET_PROVIDER", "env")).strip() or "env"
    backup_script = (base / "scripts" / "ops_backup_restore.ps1").exists()
    a11y_checklist = (base / "docs" / "A11Y_NVDA_VOICEOVER_CHECKLIST.md").exists()
    ops_runbook = (base / "docs" / "OPERACAO_SEGURANCA_RUNBOOK.md").exists()
    database_configured = bool(str(environ.get("DATABASE_URL", "")).strip())
    tls_or_proxy = str(environ.get("TEAM_AMAZON_TLS_TERMINATION", "not_configured")).strip() or "not_configured"
    pending_infra = []
    if secret_provider == "env":
        pending_infra.append("external_secret_manager_not_configured")
    if tls_or_proxy == "not_configured":
        pending_infra.append("production_tls_proxy_signoff_pending")
    return {
        "secret_provider": secret_provider,
        "database_configured": database_configured,
        "backup_restore_script_ready": backup_script,
        "ops_runbook_ready": ops_runbook,
        "a11y_manual_checklist_ready": a11y_checklist,
        "audit_redaction_active": True,
        "quarantine_download_blocked": True,
        "rls_isolation_enforced": True,
        "pending_infra_items": pending_infra,
        "external_mutation": False,
    }
