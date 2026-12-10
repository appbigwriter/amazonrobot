"""External connector posture, capabilities matrix, and fail-closed dispatch guards (GAP-12, GAP-14, GAP-15)."""

from __future__ import annotations

import csv
import base64
import gzip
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
from decimal import Decimal, InvalidOperation
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4

from .security import Redactor
from .amazon_read import AmazonReadClient, AmazonReadError, AmazonSettings


def _read_opt_in(environ: Mapping[str, str], specific_key: str, combined_key: str) -> bool:
    """Read a specific opt-in, falling back to the documented combined gate."""
    specific = str(environ.get(specific_key, "")).strip()
    if specific:
        return specific.lower() == "true"
    return str(environ.get(combined_key, "")).strip().lower() == "true"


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
    write_policy_enabled = str(environ.get("AMAZON_SP_API_WRITE_ENABLED", "")).strip().lower() == "true"
    write_signing_configured = bool(
        str(environ.get("AMAZON_SP_API_AWS_ACCESS_KEY", environ.get("AWS_ACCESS_KEY_ID", ""))).strip()
        and str(environ.get("AMAZON_SP_API_AWS_SECRET_KEY", environ.get("AWS_SECRET_ACCESS_KEY", ""))).strip()
    )
    sp_api_required = (
        "AMAZON_SP_API_CLIENT_ID",
        "AMAZON_SP_API_CLIENT_SECRET",
        "AMAZON_SP_API_REFRESH_TOKEN",
        "AMAZON_SP_API_SELLER_ID",
        "AMAZON_MARKETPLACE_ID",
    )
    sp_api_credentials_missing = any(not str(environ.get(key, "")).strip() for key in sp_api_required)
    catalog_pricing_enabled = (
        listings_read_configured
        and str(environ.get("AMAZON_SP_API_CATALOG_PRICING_ENABLED", "")).strip().lower() == "true"
        and not sp_api_credentials_missing
    )
    seller_context_matches = str(environ.get("AMAZON_SP_API_SELLER_ID", "")).strip() == str(account_id).strip()
    marketplace_context_matches = str(environ.get("AMAZON_MARKETPLACE_ID", "")).strip() == str(marketplace_id).strip()
    write_configured = listings_read_configured and write_policy_enabled and write_signing_configured
    ads_configured = all(
        bool(str(environ.get(key, "")).strip())
        for key in ("AMAZON_ADS_CLIENT_ID", "AMAZON_ADS_CLIENT_SECRET", "AMAZON_ADS_REFRESH_TOKEN", "AMAZON_ADS_PROFILE_ID")
    )
    ads_write_enabled = str(environ.get("AMAZON_ADS_WRITE_ENABLED", "")).strip().lower() == "true"
    ads_write_configured = ads_configured and ads_write_enabled
    webhook_configured = bool(str(environ.get("TEAM_AMAZON_WEBHOOK_URL", "")).strip())
    smtp_configured = bool(str(environ.get("TEAM_AMAZON_SMTP_HOST", "")).strip())
    notify_configured = webhook_configured or smtp_configured

    listings_write_blockers: list[str] = []
    if not write_policy_enabled:
        listings_write_blockers.extend(["sp_api_write_disabled_by_policy", "external_write_not_supported"])
    else:
        if sp_api_credentials_missing:
            listings_write_blockers.append("sp_api_credentials_missing")
        if not seller_context_matches or not marketplace_context_matches:
            listings_write_blockers.append("sp_api_context_mismatch")
        if not write_signing_configured:
            listings_write_blockers.append("aws_sigv4_keys_missing")
        if not listings_write_blockers:
            listings_write_blockers.extend(["approval_reference_required", "human_reconciliation_required"])

    extras = [
        {
            "id": "amazon:listings-write",
            "provider": "amazon_sp_api",
            "object_type": "listings_write",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "amazon_sp_api",
            "requirements": ["seller_id", "marketplace_id", "sp_api_write_role", "aws_sigv4_keys", "approval_reference"],
            "read_mode": "unavailable",
            "write_mode": "controlled" if write_configured else ("not_supported" if not write_policy_enabled else "credentials_missing"),
            "verification_mode": "approval_and_reconciliation" if write_configured else "policy_blocked",
            "validated_at": None,
            "evidence_id": None,
            "limitations": listings_write_blockers,
            "blockers": [] if write_configured else listings_write_blockers,
            "constraints": {"external_mutation": write_configured, "requires_execute_external": True},
            "alternative": "assisted_publication_workflow",
            "configured": write_configured,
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
            "id": "amazon:catalog-pricing",
            "provider": "amazon_sp_api",
            "object_type": "catalog_pricing",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "amazon_sp_api",
            "requirements": ["seller_id", "marketplace_id", "sp_api_catalog_pricing_role"],
            "read_mode": "read_only" if catalog_pricing_enabled else "unavailable",
            "write_mode": "not_supported",
            "verification_mode": "configuration_only",
            "validated_at": None,
            "evidence_id": None,
            "limitations": ["catalog_pricing_sync_requires_opt_in", "external_write_not_supported"],
            "blockers": [] if catalog_pricing_enabled else [
                "catalog_pricing_sync_disabled_or_credentials_missing"
            ],
            "constraints": {"external_mutation": False, "max_items_per_context": 500},
            "alternative": "manual_catalog_and_pricing_observation",
            "configured": catalog_pricing_enabled,
        },
        {
            "id": "amazon:ads-api",
            "provider": "amazon_ads_api",
            "object_type": "campaigns",
            "scope": {"account_id": account_id, "marketplace_id": marketplace_id},
            "source": "amazon_ads_api",
            "requirements": ["AMAZON_ADS_CLIENT_ID", "AMAZON_ADS_CLIENT_SECRET", "AMAZON_ADS_REFRESH_TOKEN", "AMAZON_ADS_PROFILE_ID", "ads_write_policy", "approval_reference"],
            "read_mode": "read_only" if ads_configured else "unavailable",
            "write_mode": "controlled" if ads_write_configured else ("credentials_missing" if ads_write_enabled else "not_supported"),
            "verification_mode": "approval_and_reconciliation" if ads_write_configured else "configuration_only",
            "validated_at": None,
            "evidence_id": None,
            "limitations": (["approval_reference_required", "human_reconciliation_required"] if ads_write_configured else
                            (["ads_write_credentials_missing"] if ads_write_enabled and not ads_configured else
                             (["ads_api_write_blocked", "external_connection_not_tested"] if ads_configured else ["ads_api_credentials_missing", "external_write_not_supported"]))),
            "blockers": [] if ads_write_configured else (["ads_write_credentials_missing"] if ads_write_enabled and not ads_configured else (["ads_api_write_blocked"] if ads_configured else ["ads_api_credentials_missing"])),
            "constraints": {"external_mutation": ads_write_configured, "requires_execute_external": True},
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
    worker_daemon = (base / "src" / "team_amazon" / "worker.py").exists()
    heartbeat_path = Path(str(environ.get("TEAM_AMAZON_WORKER_HEARTBEAT_PATH", "/tmp/team-amazon-worker.heartbeat")))
    heartbeat_exists = heartbeat_path.exists()
    try:
        heartbeat_max_age = max(5.0, float(environ.get("TEAM_AMAZON_WORKER_HEARTBEAT_MAX_AGE_SECONDS", "120") or "120"))
    except (TypeError, ValueError):
        heartbeat_max_age = 120.0
    try:
        heartbeat_fresh = heartbeat_exists and (time.time() - heartbeat_path.stat().st_mtime <= heartbeat_max_age)
    except OSError:
        heartbeat_fresh = False
    database_configured = bool(str(environ.get("DATABASE_URL", "")).strip())
    tls_or_proxy = str(environ.get("TEAM_AMAZON_TLS_TERMINATION", "not_configured")).strip() or "not_configured"
    agent_llm_enabled = str(environ.get("TEAM_AMAZON_AGENT_LLM_ENABLED", "")).strip().lower() == "true"
    llm_cost_pricing_configured = bool(str(environ.get("TEAM_AMAZON_LLM_INPUT_USD_PER_1K", "")).strip()) and bool(str(environ.get("TEAM_AMAZON_LLM_OUTPUT_USD_PER_1K", "")).strip())
    sp_api_write_enabled = str(environ.get("AMAZON_SP_API_WRITE_ENABLED", "")).strip().lower() == "true"
    pending_infra = []
    if secret_provider == "env":
        pending_infra.append("external_secret_manager_not_configured")
    if tls_or_proxy == "not_configured":
        pending_infra.append("production_tls_proxy_signoff_pending")
    if not worker_daemon:
        pending_infra.append("worker_daemon_entrypoint_missing")
    if heartbeat_exists and not heartbeat_fresh:
        pending_infra.append("worker_heartbeat_stale")
    if agent_llm_enabled and not llm_cost_pricing_configured:
        pending_infra.append("llm_cost_pricing_not_configured")
    return {
        "secret_provider": secret_provider,
        "database_configured": database_configured,
        "backup_restore_script_ready": backup_script,
        "ops_runbook_ready": ops_runbook,
        "worker_daemon_ready": worker_daemon,
        "worker_heartbeat_exists": heartbeat_exists,
        "worker_heartbeat_fresh": heartbeat_fresh,
        "agent_llm_enabled": agent_llm_enabled,
        "llm_cost_pricing_configured": llm_cost_pricing_configured,
        "sp_api_write_policy_enabled": sp_api_write_enabled,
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
                        if not isinstance(data, Mapping):
                            return ""
                        # Accept the simple hook contract plus common Vault KV
                        # v2/AWS-compatible wrappers without logging or
                        # interpreting any other response fields.
                        candidates: list[Any] = [data.get("value")]
                        nested = data.get("data")
                        if isinstance(nested, Mapping):
                            candidates.append(nested.get("value"))
                            nested_data = nested.get("data")
                            if isinstance(nested_data, Mapping):
                                candidates.append(nested_data.get("value"))
                                candidates.append(nested_data.get(key))
                            candidates.append(nested.get(key))
                        candidates.append(data.get(key))
                        return next((str(value).strip() for value in candidates
                                     if isinstance(value, str) and value.strip()), "")
                except Exception:
                    return ""
        return ""

    def resolved_environment(self, keys: tuple[str, ...] = ()) -> dict[str, str]:
        """Return an in-memory environment view with requested secrets resolved.

        The returned mapping is only passed to connector constructors and is
        never serialized or logged. Keeping the base environment intact also
        preserves non-secret feature flags and endpoint settings.
        """
        resolved = dict(self.environ)
        for key in keys:
            value = self.resolve(key)
            if value:
                resolved[key] = value
        return resolved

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
            keys = (
                "AMAZON_SP_API_CLIENT_ID", "AMAZON_SP_API_CLIENT_SECRET",
                "AMAZON_SP_API_REFRESH_TOKEN", "AMAZON_SP_API_SELLER_ID",
                "AMAZON_MARKETPLACE_ID", "AMAZON_SP_API_AWS_ACCESS_KEY",
                "AMAZON_SP_API_AWS_SECRET_KEY", "AMAZON_SP_API_AWS_SESSION_TOKEN",
                "AMAZON_SP_API_AWS_REGION",
            )
            return AmazonReadClient(AmazonSettings.from_env(self.vault.resolved_environment(keys)))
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

    def _provider_status(self, error: AmazonReadError) -> dict[str, Any]:
        """Expose status plus a safe remediation hint, never response content.

        Amazon commonly answers a correctly signed request with HTTP 403 when
        the seller has not granted the SP-API role for that resource. Returning
        the role/action hint lets the operator fix the account without logging
        the provider response or any credential material.
        """
        result: dict[str, Any] = {}
        if isinstance(error.status, int):
            result["provider_status"] = error.status
        if error.status == 403:
            roles = {
                "amazon_sp_api_pricing": ["Pricing"],
                "amazon_sp_api_catalog": ["Product Listing"],
                "amazon_sp_api_reports": ["Report"],
            }.get(self.provider, [])
            result["resolution_hint"] = {
                "code": "amazon_role_or_scope_required",
                "provider": self.provider,
                "required_roles": roles,
                "next_action": "Review the SP-API app role, seller authorization, and marketplace scope before retrying.",
            }
        return result


class SpApiReportsClient(BaseAmazonExternalConnector):
    provider = "amazon_sp_api_reports"

    @staticmethod
    def _decode_report_document(document: Mapping[str, Any], encrypted: bytes) -> bytes:
        """Decrypt/decompress a Reports API document without trusting its name."""
        details = document.get("encryptionDetails") or document.get("encryption_details")
        content = encrypted
        if details:
            try:
                from cryptography.hazmat.backends import default_backend
                from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
                key = base64.b64decode(str(details["key"]))
                iv = base64.b64decode(str(details["initializationVector"]))
                decryptor = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend()).decryptor()
                content = decryptor.update(encrypted) + decryptor.finalize()
                # SP-API uses PKCS#7 padding for encrypted report documents.
                padding = content[-1] if content else 0
                if not 1 <= padding <= 16 or content[-padding:] != bytes([padding]) * padding:
                    raise ValueError("invalid_padding")
                content = content[:-padding]
            except (KeyError, ValueError, TypeError, IndexError) as exc:
                raise ValueError("report_decryption_failed") from exc
            except ImportError as exc:
                raise ValueError("report_crypto_dependency_missing") from exc
        algorithm = str(document.get("compressionAlgorithm") or document.get("compression_algorithm") or "").upper()
        try:
            if algorithm == "GZIP":
                content = gzip.decompress(content)
            elif algorithm == "ZIP":
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    names = [name for name in archive.namelist() if not name.endswith("/")]
                    if len(names) != 1:
                        raise ValueError("report_zip_shape_invalid")
                    content = archive.read(names[0])
        except (OSError, zipfile.BadZipFile, ValueError) as exc:
            raise ValueError("report_decompression_failed") from exc
        return content

    def list_reports(self, *, marketplace_id: str, report_type: str | None = None,
                     next_token: str | None = None) -> dict[str, Any]:
        client = self._sp_api()
        if client is None:
            return self._blocked("reports_credentials_missing", "Credenciais SP-API incompletas.")
        params: dict[str, str] = {"marketplaceIds": marketplace_id}
        if report_type:
            params["reportTypes"] = report_type
        if next_token:
            params["nextToken"] = next_token
        try:
            data = client.request_json("GET", "/reports/2021-06-30/reports", params=params)
            return {"status": "observed", "reports": data.get("reports", []),
                    "next_token": data.get("nextToken"), "external_mutation": False}
        except AmazonReadError as exc:
            return self._blocked(exc.code, "SP-API Reports não respondeu.", extra=self._provider_status(exc))

    def get_report(self, *, report_id: str) -> dict[str, Any]:
        client = self._sp_api()
        if client is None:
            return self._blocked("reports_credentials_missing", "Credenciais SP-API incompletas.", extra={"report_id": report_id})
        try:
            data = client.request_json("GET", f"/reports/2021-06-30/reports/{urllib.parse.quote(report_id, safe='')}")
            return {"status": "observed", "report": data, "external_mutation": False}
        except AmazonReadError as exc:
            return self._blocked(exc.code, "SP-API Reports não respondeu.", extra={"report_id": report_id, **self._provider_status(exc)})

    def download_report_document(self, *, report_document_id: str, max_bytes: int = 50 * 1024 * 1024) -> dict[str, Any]:
        client = self._sp_api()
        if client is None:
            return self._blocked("reports_credentials_missing", "Credenciais SP-API incompletas.", extra={"report_document_id": report_document_id})
        try:
            document = client.request_json(
                "GET", f"/reports/2021-06-30/documents/{urllib.parse.quote(report_document_id, safe='')}"
            )
            url = str(document.get("url") or "").strip()
            parsed = urllib.parse.urlsplit(url)
            if parsed.scheme != "https" or not parsed.hostname or not (parsed.hostname.endswith("amazonaws.com") or parsed.hostname.endswith("amazon.com")):
                return self._blocked("report_document_url_not_allowed", "URL do documento não pertence a um domínio Amazon permitido.")
            req = urllib.request.Request(url, headers={"Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=20) as response:
                content_length = int(response.headers.get("Content-Length") or 0)
                if content_length > max_bytes:
                    return self._blocked("report_document_too_large", "Documento excede o limite de tamanho.")
                chunks: list[bytes] = []
                total = 0
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        return self._blocked("report_document_too_large", "Documento excede o limite de tamanho.")
                    chunks.append(chunk)
            content = self._decode_report_document(document, b"".join(chunks))
            return {"status": "downloaded", "report_document_id": report_document_id,
                    "content": content, "content_type": "application/octet-stream",
                    "bytes": len(content), "external_mutation": False}
        except (AmazonReadError, urllib.error.URLError, ValueError, OSError) as exc:
            code = getattr(exc, "code", "report_document_failed")
            return self._blocked(str(code), "Falha ao obter ou decodificar documento de Reports.")

    @staticmethod
    def _parse_report_rows(content: bytes) -> list[dict[str, Any]]:
        text = content.decode("utf-8-sig", errors="strict")
        sample = text[:4096]
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters="\t,;").delimiter
        except csv.Error:
            delimiter = "\t"
        rows = csv.DictReader(io.StringIO(text), delimiter=delimiter)
        result: list[dict[str, Any]] = []
        for row in rows:
            normalized = {str(key).strip(): value for key, value in row.items() if key is not None}
            if not normalized.get("sku"):
                normalized["sku"] = normalized.get("seller-sku") or normalized.get("merchant-sku") or ""
            if str(normalized.get("sku") or "").strip():
                result.append(normalized)
        return result

    def _rows_from_report(self, report_meta: Mapping[str, Any]) -> dict[str, Any]:
        """Resolve one completed report into normalized rows."""
        report_id = str(report_meta.get("reportId") or "").strip()
        if not report_id:
            return self._blocked("report_id_missing", "Relatório concluído sem reportId.")
        detail = self.get_report(report_id=report_id)
        if detail.get("status") != "observed":
            return detail
        report = detail.get("report") or {}
        document_id = str(report.get("reportDocumentId") or "").strip()
        if not document_id:
            return {"status": "waiting_data", "reason": "report_document_not_ready", "report_id": report_id,
                    "items": [], "external_mutation": False}
        document = self.download_report_document(report_document_id=document_id)
        if document.get("status") != "downloaded":
            return document
        try:
            items = self._parse_report_rows(document["content"])
        except (UnicodeDecodeError, csv.Error, ValueError):
            return self._blocked("report_rows_invalid", "Documento de relatório não possui linhas tabulares válidas.")
        return {"status": "completed", "report_id": report_id, "report_document_id": document_id,
                "items": items, "source": "amazon_sp_api_reports", "external_mutation": False}

    def fetch_latest_report_rows(self, *, marketplace_id: str, report_type: str | None = None) -> dict[str, Any]:
        """Fetch the newest completed report and expose normalized SKU rows."""
        listing = self.list_reports(marketplace_id=marketplace_id, report_type=report_type)
        if listing.get("status") != "observed":
            return listing
        reports = listing.get("reports") or []
        completed = [item for item in reports if isinstance(item, Mapping) and item.get("processingStatus") == "DONE"]
        if not completed:
            return {"status": "waiting_data", "reason": "completed_report_not_found", "items": [], "external_mutation": False}
        latest = sorted(completed, key=lambda item: str(item.get("processingEndTime") or item.get("createdTime") or ""), reverse=True)[0]
        result = self._rows_from_report(latest)
        if result.get("status") == "completed":
            result["next_token"] = None
        return result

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
            report_type = str(self.vault.environ.get("AMAZON_SP_API_REPORT_TYPE", "")).strip() or None
            listing = self.list_reports(marketplace_id=marketplace_id, report_type=report_type, next_token=cursor)
            if listing.get("status") != "observed":
                return {"items": [], "next_token": None, "blocked": listing}
            reports = listing.get("reports") or []
            completed = [item for item in reports if isinstance(item, Mapping) and item.get("processingStatus") == "DONE"]
            if not completed:
                next_token = listing.get("next_token")
                if next_token:
                    return {"items": [], "next_token": next_token, "source": "amazon_sp_api_reports",
                            "warning": "completed_report_not_found_on_page"}
                return {"status": "waiting_data", "items": [], "next_token": None,
                        "source": "amazon_sp_api_reports", "warning": "completed_report_not_found"}
            latest = sorted(completed, key=lambda item: str(item.get("processingEndTime") or item.get("createdTime") or ""), reverse=True)[0]
            result = self._rows_from_report(latest)
            if result.get("status") == "completed":
                return {"items": result.get("items", []), "next_token": listing.get("next_token"),
                        "source": result.get("source", "amazon_sp_api_reports"),
                        "report_id": result.get("report_id")}
            if result.get("status") == "waiting_data" and listing.get("next_token"):
                return {"items": [], "next_token": listing.get("next_token"),
                        "source": "amazon_sp_api_reports", "warning": result.get("reason")}
            return {"items": [], "next_token": None, "blocked": result}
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
        enabled = _read_opt_in(self.vault.environ, "AMAZON_SP_API_PRICING_ENABLED", "AMAZON_SP_API_CATALOG_PRICING_ENABLED")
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
                return self._blocked(exc.code, "SP-API Pricing não respondeu.", extra={"asin": asin, **self._provider_status(exc)})
        req = urllib.request.Request(f"{endpoint.rstrip('/')}?asin={asin}&marketplaceId={marketplace_id}", headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=6) as resp:
                return {"status": "observed", "external_mutation": False, "payload": json.loads(resp.read().decode("utf-8"))}
        except Exception as exc:
            return self._blocked("pricing_fetch_failed", Redactor.text(str(exc)), extra={"asin": asin})

    def fetch_catalog_item(self, *, asin: str, marketplace_id: str) -> dict[str, Any]:
        """Read the official Catalog Items representation for one ASIN."""
        enabled = _read_opt_in(self.vault.environ, "AMAZON_SP_API_CATALOG_ENABLED", "AMAZON_SP_API_CATALOG_PRICING_ENABLED")
        if not enabled:
            return self._blocked("catalog_connector_not_configured", "Conector SP-API Catalog não habilitado.", extra={"asin": asin})
        client = self._sp_api()
        if client is None:
            return self._blocked("catalog_credentials_missing", "Credenciais SP-API incompletas.", extra={"asin": asin})
        try:
            data = client.request_json(
                "GET", f"/catalog/2022-04-01/items/{urllib.parse.quote(asin, safe='')}",
                params={"marketplaceIds": marketplace_id, "includedData": "summaries,attributes,identifiers,relationships,salesRanks"},
            )
            return {"status": "observed", "external_mutation": False, "asin": asin,
                    "payload": data, "source": "amazon_sp_api_catalog"}
        except AmazonReadError as exc:
            return self._blocked(exc.code, "SP-API Catalog não respondeu.", extra={"asin": asin, **self._provider_status(exc)})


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

    def update_campaign_budget(self, *, campaign_id: str, daily_budget: Any,
                               authorization_ref: str | None) -> dict[str, Any]:
        """Update one Sponsored Products daily budget under an explicit gate.

        The default contract is the documented SP v3 ``PUT /sp/campaigns``
        operation. An endpoint override is supported for accounts migrated to
        Amazon's unified Ads API, but the authorization and idempotent service
        gates remain mandatory in either case.
        """
        write_enabled = str(self.vault.resolve("AMAZON_ADS_WRITE_ENABLED") or self.vault.environ.get("AMAZON_ADS_WRITE_ENABLED", "")).strip().lower() == "true"
        if not write_enabled:
            return self._blocked("ads_write_disabled_by_policy", "Escrita Amazon Ads desativada por política.", extra={"campaign_id": campaign_id})
        if not authorization_ref or not str(authorization_ref).strip():
            return self._blocked("ads_authorization_required", "Alteração de orçamento exige referência de aprovação.", extra={"campaign_id": campaign_id})
        if not isinstance(campaign_id, str) or not campaign_id.strip() or len(campaign_id.strip()) > 120:
            return self._blocked("ads_campaign_id_invalid", "Campanha Ads inválida.")
        try:
            budget = Decimal(str(daily_budget))
        except (InvalidOperation, TypeError, ValueError):
            return self._blocked("ads_budget_invalid", "Orçamento diário inválido.", extra={"campaign_id": campaign_id})
        if not budget.is_finite() or budget <= 0:
            return self._blocked("ads_budget_invalid", "Orçamento diário deve ser positivo.", extra={"campaign_id": campaign_id})
        if not self.is_configured():
            return self._blocked("ads_credentials_missing", "Credenciais Amazon Ads API ausentes.", extra={"campaign_id": campaign_id})
        try:
            token = self._access_token()
        except RuntimeError:
            return self._blocked("ads_token_failed", "Não foi possível obter token OAuth da Amazon Ads.", extra={"campaign_id": campaign_id})
        endpoint = str(self.vault.environ.get("AMAZON_ADS_WRITE_ENDPOINT", "")).strip() or str(self.vault.environ.get("AMAZON_ADS_ENDPOINT", "https://advertising-api.amazon.com")).strip().rstrip("/") + "/sp/campaigns"
        payload = {"campaigns": [{"campaignId": campaign_id.strip(), "budget": {"budget": float(budget), "budgetType": "DAILY"}}]}
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Accept": "application/json", "Content-Type": str(self.vault.environ.get("AMAZON_ADS_WRITE_CONTENT_TYPE", "application/vnd.spCampaign.v3+json")),
                     "Authorization": f"Bearer {token}",
                     "Amazon-Advertising-API-ClientId": self.vault.resolve("AMAZON_ADS_CLIENT_ID"),
                     "Amazon-Advertising-API-Scope": self.vault.resolve("AMAZON_ADS_PROFILE_ID"),
                     "X-Auth-Ref": str(authorization_ref).strip()},
            method="PUT",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw) if raw else {}
            return {"status": "submitted", "external_mutation": True,
                    "campaign_id": campaign_id.strip(), "daily_budget": str(budget),
                    "provider_reference": data.get("campaignId") or data.get("requestId"),
                    "payload": data}
        except Exception as exc:
            return self._blocked("ads_write_failed", Redactor.text(str(exc)), extra={"campaign_id": campaign_id})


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
    """Render persisted export record as JSON, CSV, XLSX, HTML, or a minimal valid PDF."""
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

    if fmt_clean == "pdf":
        rendered = json.dumps(export, indent=2, ensure_ascii=False, default=str)
        lines = [f"Team Amazon - {kind}", f"ID: {export_id}",
                 f"Checksum: {str(export.get('checksum') or '')}", ""]
        for raw_line in rendered.splitlines():
            text = raw_line
            while len(text) > 100:
                lines.append(text[:100])
                text = text[100:]
            lines.append(text)
        lines = lines[:52]

        def pdf_text(value: str) -> str:
            safe = value.encode("cp1252", errors="replace").decode("cp1252")
            return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        commands = ["BT", "/F1 9 Tf", "50 760 Td"]
        for index, line in enumerate(lines):
            if index:
                commands.append("0 -14 Td")
            commands.append(f"({pdf_text(line)}) Tj")
        commands.append("ET")
        stream = "\n".join(commands).encode("cp1252", errors="replace")
        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        ]
        out = io.BytesIO(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        out.seek(0, io.SEEK_END)
        offsets = [0]
        for number, obj in enumerate(objects, start=1):
            offsets.append(out.tell())
            out.write(f"{number} 0 obj\n".encode())
            out.write(obj)
            out.write(b"\nendobj\n")
        xref = out.tell()
        out.write(f"xref\n0 {len(objects) + 1}\n".encode())
        out.write(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            out.write(f"{offset:010d} 00000 n \n".encode())
        out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
        return out.getvalue(), "application/pdf", f"team-amazon-{kind}-{export_id}.pdf"

    return json.dumps(export, ensure_ascii=False, default=str).encode("utf-8"), "application/json", f"team-amazon-{kind}-{export_id}.json"
