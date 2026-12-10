"""External connector posture, capabilities matrix, and fail-closed dispatch guards (GAP-12, GAP-14, GAP-15)."""

from __future__ import annotations

import csv
import hashlib
import html as _html
import io
import json
import os
import smtplib
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4

from .security import Redactor
from .amazon_read import AmazonReadClient, AmazonReadError, AmazonSettings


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


class SecretVaultProvider:
    """Resolve runtime secrets via Vault hook when configured, otherwise safe env lookup."""

    def __init__(self, environ: Mapping[str, str] | None = None) -> None:
        self.environ = environ or os.environ
        self.provider = str(self.environ.get("TEAM_AMAZON_SECRET_PROVIDER", "env")).strip() or "env"
        self.vault_url = str(self.environ.get("TEAM_AMAZON_VAULT_URL", "")).strip()

    def resolve(self, key: str) -> str:
        direct = str(self.environ.get(key, "")).strip()
        if direct:
            return direct
        if self.provider != "env" and self.vault_url:
            vault_token = str(self.environ.get("TEAM_AMAZON_VAULT_TOKEN", "")).strip()
            if vault_token:
                req = urllib.request.Request(
                    f"{self.vault_url.rstrip('/')}/{key}",
                    headers={"Authorization": f"Bearer {vault_token}", "Accept": "application/json"},
                )
                try:
                    with urllib.request.urlopen(req, timeout=4) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                        return str(data.get("value") or "").strip()
                except Exception:
                    return ""
        return ""

    def posture(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "vault_hook_configured": bool(self.vault_url),
            "never_logs_secrets": True,
        }


class QuarantinedArtifactStore:
    """Persist verified binaries with SHA-256 checksum and optional AV scanner hook."""

    def __init__(self, base_dir: Path | None = None, environ: Mapping[str, str] | None = None) -> None:
        self.environ = environ or os.environ
        configured = str(self.environ.get("TEAM_AMAZON_OBJECT_STORE_DIR", "")).strip()
        self.base_dir = Path(configured) if configured else (base_dir or (Path(__file__).resolve().parents[2] / "artifacts" / "store"))
        self.av_webhook = str(self.environ.get("TEAM_AMAZON_AV_WEBHOOK_URL", "")).strip()

    def scan_and_store(self, *, context_key: str, filename: str, content: bytes) -> dict[str, Any]:
        sha256 = hashlib.sha256(content).hexdigest()
        quarantine_reason: str | None = None
        if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in content:
            quarantine_reason = "av_signature_match"
        elif self.av_webhook:
            req = urllib.request.Request(
                self.av_webhook,
                data=json.dumps({"sha256": sha256, "size": len(content), "filename": filename}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=4) as resp:
                    verdict = json.loads(resp.read().decode("utf-8"))
                    if verdict.get("infected") or verdict.get("status") == "quarantined":
                        quarantine_reason = str(verdict.get("reason") or "av_scanner_quarantined")
            except Exception:
                quarantine_reason = "av_scanner_unreachable"

        safe_ctx = hashlib.sha256(context_key.encode("utf-8")).hexdigest()[:16]
        target_dir = self.base_dir / safe_ctx
        target_dir.mkdir(parents=True, exist_ok=True)
        object_key = f"{uuid4().hex}-{Path(filename).name}"
        target_path = target_dir / object_key
        target_path.write_bytes(content)
        return {
            "object_key": f"{safe_ctx}/{object_key}",
            "sha256": sha256,
            "size_bytes": len(content),
            "quarantined": bool(quarantine_reason),
            "quarantine_reason": quarantine_reason,
            "av_mode": "webhook" if self.av_webhook else "local_checksum_and_signature",
        }


class BaseAmazonExternalConnector:
    """Fail-closed external connector base: HTTP when explicitly authorized, structured block otherwise."""

    provider: str = "external"

    def __init__(self, vault: SecretVaultProvider | None = None) -> None:
        self.vault = vault or SecretVaultProvider()

    def _sp_api(self) -> AmazonReadClient | None:
        """Build the signed SP-API client when complete credentials exist."""
        try:
            return AmazonReadClient(AmazonSettings.from_env(self.vault.environ))
        except AmazonReadError:
            return None

    @staticmethod
    def _blocked(code: str, reason: str, *, extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return {
            "status": code,
            "reason": reason,
            "external_mutation": False,
            "observed_at": None,
            **dict(extra or {}),
        }


class SpApiReportsClient(BaseAmazonExternalConnector):
    provider = "amazon_sp_api_reports"

    def fetch_page(self, *, account_id: str, marketplace_id: str, cursor: str | None = None,
                   rows_override: list[Mapping[str, Any]] | None = None) -> dict[str, Any]:
        if rows_override is not None:
            return {"items": list(rows_override), "next_token": None, "source": "assisted_report_import"}
        enabled = str(self.vault.environ.get("AMAZON_SP_API_REPORTS_ENABLED", "")).strip().lower() == "true"
        endpoint = str(self.vault.environ.get("AMAZON_SP_API_REPORTS_ENDPOINT", "")).strip()
        if not enabled or not endpoint:
            client = self._sp_api() if enabled else None
            if client is None:
                return {
                    "items": [],
                    "next_token": None,
                    "blocked": self._blocked("reports_sync_disabled_or_unconfigured", "SP-API Reports sync exige opt-in e credenciais SP-API válidas."),
                }
            try:
                data = client.request_json(
                    "GET", "/reports/2021-06-30/reports",
                    params={"marketplaceIds": marketplace_id, **({"nextToken": cursor} if cursor else {})},
                )
                return {"items": data.get("reports", data.get("items", [])),
                        "next_token": data.get("nextToken"), "source": "amazon_sp_api_reports"}
            except AmazonReadError as exc:
                return {"items": [], "next_token": None,
                        "blocked": self._blocked(exc.code, "SP-API Reports não respondeu.")}
        req = urllib.request.Request(
            f"{endpoint.rstrip('/')}?sellerId={account_id}&marketplaceId={marketplace_id}" + (f"&nextToken={cursor}" if cursor else ""),
            headers={"Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {"items": data.get("items", []), "next_token": data.get("next_token"), "source": "amazon_sp_api_reports"}
        except Exception as exc:
            return {"items": [], "next_token": None, "blocked": self._blocked("reports_fetch_failed", Redactor.text(str(exc)))}


class SpApiCatalogPricingClient(BaseAmazonExternalConnector):
    provider = "amazon_sp_api_pricing"

    def fetch_competitive_pricing(self, *, asin: str, marketplace_id: str) -> dict[str, Any]:
        enabled = str(self.vault.environ.get("AMAZON_SP_API_PRICING_ENABLED", "")).strip().lower() == "true"
        if not enabled:
            return self._blocked("pricing_connector_not_configured", "Conector SP-API Pricing/Catalog Search não habilitado neste ambiente.", extra={"asin": asin, "marketplace_id": marketplace_id})
        endpoint = str(self.vault.environ.get("AMAZON_SP_API_PRICING_ENDPOINT", "")).strip()
        if not endpoint:
            client = self._sp_api()
            if client is None:
                return self._blocked("pricing_endpoint_missing", "Endpoint SP-API Pricing ausente.", extra={"asin": asin})
            try:
                data = client.request_json("GET", f"/products/pricing/v0/items/{asin}",
                                           params={"MarketplaceId": marketplace_id})
                return {"status": "observed", "external_mutation": False, "payload": data,
                        "source": "amazon_sp_api_pricing"}
            except AmazonReadError as exc:
                return self._blocked(exc.code, "SP-API Pricing não respondeu.", extra={"asin": asin})
        req = urllib.request.Request(f"{endpoint.rstrip('/')}?asin={asin}&marketplaceId={marketplace_id}", headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=6) as resp:
                return {"status": "observed", "external_mutation": False, "payload": json.loads(resp.read().decode("utf-8"))}
        except Exception as exc:
            return self._blocked("pricing_fetch_failed", Redactor.text(str(exc)), extra={"asin": asin})


class SpApiListingsWriteClient(BaseAmazonExternalConnector):
    provider = "amazon_sp_api_listings_write"

    def submit_listing_patch(self, *, seller_id: str, marketplace_id: str, sku: str, payload: Mapping[str, Any],
                             authorized_reference: str | None) -> dict[str, Any]:
        write_enabled = str(self.vault.environ.get("AMAZON_SP_API_WRITE_ENABLED", "")).strip().lower() == "true"
        if not write_enabled:
            return self._blocked("blocked_by_policy", "Escrita SP-API desativada por política (AMAZON_SP_API_WRITE_ENABLED != true).", extra={"sku": sku})
        if not authorized_reference:
            return self._blocked("authorization_required", "Envio externo exige referência de aprovação vigente.", extra={"sku": sku})
        endpoint = str(self.vault.environ.get("AMAZON_SP_API_WRITE_ENDPOINT", "")).strip()
        if not endpoint:
            client = self._sp_api()
            if client is None:
                return self._blocked("sp_api_write_endpoint_missing", "Endpoint SP-API write não configurado.", extra={"sku": sku})
            try:
                data = client.request_json(
                    "PATCH", f"/listings/2020-09-01/items/{urllib.parse.quote(seller_id, safe='')}/{urllib.parse.quote(sku, safe='')}",
                    params={"marketplaceIds": marketplace_id}, payload=payload, allow_mutation=True,
                )
                return {"status": "submitted", "external_mutation": True,
                        "provider_reference": data.get("submissionId") or data.get("id"),
                        "payload": data}
            except AmazonReadError as exc:
                return self._blocked(exc.code, "SP-API Listings write não respondeu.", extra={"sku": sku})
        req = urllib.request.Request(
            endpoint,
            data=json.dumps({"seller_id": seller_id, "marketplace_id": marketplace_id, "sku": sku, "payload": dict(payload)}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Auth-Ref": authorized_reference},
            method="PATCH",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {"status": "submitted", "external_mutation": True, "provider_reference": data.get("submissionId") or data.get("id")}
        except Exception as exc:
            return self._blocked("sp_api_write_failed", Redactor.text(str(exc)), extra={"sku": sku})


class AmazonAdsApiClient(BaseAmazonExternalConnector):
    provider = "amazon_ads_api"

    def __init__(self, vault: SecretVaultProvider | None = None) -> None:
        super().__init__(vault)
        self._token = ""
        self._token_expires = 0.0

    def is_configured(self) -> bool:
        return all(bool(self.vault.resolve(k)) for k in ("AMAZON_ADS_CLIENT_ID", "AMAZON_ADS_CLIENT_SECRET", "AMAZON_ADS_REFRESH_TOKEN", "AMAZON_ADS_PROFILE_ID"))

    def _access_token(self) -> str:
        if self._token and time.monotonic() < self._token_expires:
            return self._token
        req = urllib.request.Request(
            "https://api.amazon.com/auth/o2/token",
            data=(
                f"grant_type=refresh_token&refresh_token={urllib.parse.quote(self.vault.resolve('AMAZON_ADS_REFRESH_TOKEN'))}"
                f"&client_id={urllib.parse.quote(self.vault.resolve('AMAZON_ADS_CLIENT_ID'))}"
                f"&client_secret={urllib.parse.quote(self.vault.resolve('AMAZON_ADS_CLIENT_SECRET'))}"
            ).encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            token = str(data.get("access_token") or "").strip()
            expires = int(data.get("expires_in") or 0)
            if not token or expires <= 0:
                raise ValueError
        except Exception as exc:
            raise RuntimeError("ads_token_failed") from exc
        self._token = token
        self._token_expires = time.monotonic() + max(30, expires - 60)
        return token

    def fetch_campaigns(self, *, marketplace_id: str) -> dict[str, Any]:
        if not self.is_configured():
            return self._blocked("ads_credentials_missing", "Credenciais Amazon Ads API ausentes.", extra={"marketplace_id": marketplace_id})
        endpoint = str(self.vault.environ.get("AMAZON_ADS_ENDPOINT", "https://advertising-api.amazon.com")).strip()
        try:
            token = self._access_token()
        except RuntimeError:
            return self._blocked("ads_token_failed", "Não foi possível obter token OAuth da Amazon Ads.", extra={"marketplace_id": marketplace_id})
        req = urllib.request.Request(
            f"{endpoint.rstrip('/')}/sp/campaigns?marketplaceId={marketplace_id}",
            headers={"Accept": "application/json", "Authorization": f"Bearer {token}",
                     "Amazon-Advertising-API-ClientId": self.vault.resolve("AMAZON_ADS_CLIENT_ID"),
                     "Amazon-Advertising-API-Scope": self.vault.resolve("AMAZON_ADS_PROFILE_ID")},
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {"status": "observed", "external_mutation": False, "campaigns": data.get("campaigns", [])}
        except Exception as exc:
            return self._blocked("ads_fetch_failed", Redactor.text(str(exc)))


class SellerCentralSupportClient(BaseAmazonExternalConnector):
    provider = "amazon_seller_central_support"

    def submit_dossier_ticket(self, *, account_id: str, marketplace_id: str, dossier: Mapping[str, Any]) -> dict[str, Any]:
        return self._blocked(
            "manual_channel_only",
            "Não há API pública transacional de abertura de tickets Seller Central; utilize o dossiê redigido manualmente.",
            extra={"account_id": account_id, "marketplace_id": marketplace_id, "subject": dossier.get("subject")},
        )


class NotificationDispatcher(BaseAmazonExternalConnector):
    provider = "external_notifications"

    def dispatch(self, *, channel: str, recipient: str, subject: str, body: str,
                 quiet_hours_active: bool = False) -> dict[str, Any]:
        if quiet_hours_active:
            return {"status": "suppressed", "reason": "quiet_hours_active", "channel": channel, "external_mutation": False}
        clean_body = Redactor.text(body)
        if channel == "webhook":
            webhook_url = self.vault.resolve("TEAM_AMAZON_WEBHOOK_URL")
            if not webhook_url:
                return {"status": "failed", "reason": "webhook_not_configured", "channel": channel, "external_mutation": False}
            req = urllib.request.Request(
                webhook_url,
                data=json.dumps({"recipient": recipient, "subject": subject, "body": clean_body}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=5):
                    return {"status": "delivered", "channel": "webhook", "external_mutation": True}
            except Exception as exc:
                return {"status": "failed", "reason": Redactor.text(str(exc)), "channel": "webhook", "external_mutation": False}
        if channel == "email":
            smtp_host = self.vault.resolve("TEAM_AMAZON_SMTP_HOST")
            if not smtp_host:
                return {"status": "failed", "reason": "smtp_not_configured", "channel": channel, "external_mutation": False}
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = self.vault.resolve("TEAM_AMAZON_SMTP_FROM") or "noreply@team-amazon.local"
            msg["To"] = recipient
            msg.set_content(clean_body)
            try:
                port = int(self.vault.resolve("TEAM_AMAZON_SMTP_PORT") or "25")
                with smtplib.SMTP(smtp_host, port, timeout=5) as server:
                    server.send_message(msg)
                return {"status": "delivered", "channel": "email", "external_mutation": True}
            except Exception as exc:
                return {"status": "failed", "reason": Redactor.text(str(exc)), "channel": "email", "external_mutation": False}
        if channel == "in_app":
            return {"status": "delivered", "channel": "in_app", "external_mutation": False}
        return {"status": "failed", "reason": f"unsupported_channel:{channel}", "channel": channel, "external_mutation": False}


def render_export_artifact(export: Mapping[str, Any], *, fmt: str = "json") -> tuple[bytes, str, str]:
    """Render persisted export record as JSON, CSV, minimal valid XLSX (OpenXML), or print-ready HTML/PDF."""
    fmt_clean = fmt.strip().lower()
    export_id = str(export.get("id") or "export")
    kind = str(export.get("kind") or "reports")
    payload = export.get("payload") or {}
    if fmt_clean == "csv":
        buf = io.StringIO()
        items = payload.get("items") or ([payload.get("report")] if payload.get("report") else [payload])
        flat_rows = [dict(row) if isinstance(row, Mapping) else {"value": row} for row in items]
        keys = sorted({str(k) for row in flat_rows for k in row.keys()}) or ["export_id"]
        writer = csv.DictWriter(buf, fieldnames=keys)
        writer.writeheader()
        for row in flat_rows:
            writer.writerow({k: json.dumps(row.get(k), ensure_ascii=False, default=str) if isinstance(row.get(k), (dict, list)) else row.get(k, "") for k in keys})
        return buf.getvalue().encode("utf-8"), "text/csv; charset=utf-8", f"team-amazon-{kind}-{export_id}.csv"

    if fmt_clean == "xlsx":
        items = payload.get("items") or ([payload.get("report")] if payload.get("report") else [payload])
        flat_rows = [dict(row) if isinstance(row, Mapping) else {"value": row} for row in items]
        headers = sorted({str(k) for row in flat_rows for k in row.keys()}) or ["export_id"]
        rows_xml = ["".join(f'<c t="inlineStr"><is><t>{_html.escape(str(h))}</t></is></c>' for h in headers)]
        for r in flat_rows:
            cells = []
            for h in headers:
                v = r.get(h, "")
                if isinstance(v, (dict, list)):
                    v = json.dumps(v, ensure_ascii=False, default=str)
                cells.append(f'<c t="inlineStr"><is><t>{_html.escape(str(v))}</t></is></c>')
            rows_xml.append("".join(cells))
        sheet_rows = "".join(f"<row>{row}</row>" for row in rows_xml)
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
            zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
            zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="TeamAmazon" sheetId="1" r:id="rId1"/></sheets></workbook>')
            zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            zf.writestr("xl/worksheets/sheet1.xml", f'<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{sheet_rows}</sheetData></worksheet>')
        return out.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f"team-amazon-{kind}-{export_id}.xlsx"

    if fmt_clean == "html":
        rendered = _html.escape(json.dumps(export, indent=2, ensure_ascii=False, default=str))
        doc = f"<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><title>Team Amazon Export {export_id}</title><style>body{{font-family:sans-serif;margin:2rem}}pre{{background:#f5f7fa;padding:1rem;border-radius:8px;overflow:auto}}</style></head><body><h1>Relatório Team Amazon ({_html.escape(kind)})</h1><p>ID: {_html.escape(export_id)} · Checksum: {_html.escape(str(export.get('checksum') or ''))}</p><pre>{rendered}</pre></body></html>"
        return doc.encode("utf-8"), "text/html; charset=utf-8", f"team-amazon-{kind}-{export_id}.html"

    return json.dumps(export, ensure_ascii=False, default=str).encode("utf-8"), "application/json", f"team-amazon-{kind}-{export_id}.json"
