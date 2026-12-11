"""Real browser E2E test over the built React SPA + FastAPI server via Chrome CDP."""
from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from uuid import NAMESPACE_URL, uuid4, uuid5

import httpx
import pytest
import uvicorn
import websockets

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.approval_service import canonical_payload_hash
from team_amazon.contracts import ConflictError, DomainError

CHROME_PATH = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
DIST_INDEX = Path(__file__).resolve().parents[1] / "app" / "web" / "dist" / "index.html"


class InMemoryE2EDB:
    """Thread-safe in-memory repository implementing the Phase 1 persistence contract."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.products: list[dict[str, Any]] = []
        self.cases: list[dict[str, Any]] = []
        self.tasks: list[dict[str, Any]] = []
        self.evidences: list[dict[str, Any]] = []
        self.proposals: list[dict[str, Any]] = []
        self.proposal_evidence: list[dict[str, Any]] = []
        self.approvals: list[dict[str, Any]] = []
        self.executions: list[dict[str, Any]] = []
        self.publications: list[dict[str, Any]] = []
        self.rules: list[dict[str, Any]] = []
        self.agent_jobs: list[dict[str, Any]] = []
        self.usage_events: list[dict[str, Any]] = []
        self.access_grants: list[dict[str, Any]] = []
        self.autonomy_rules: list[dict[str, Any]] = []
        self.ops_incidents: list[dict[str, Any]] = []
        self.ops_restore_gates: list[dict[str, Any]] = []
        self.audits: list[dict[str, Any]] = []
        self.onboarding: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        self.pause_barriers: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.idempotency: dict[tuple[str, str], Any] = {}
        self.checkpoints: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        self.exports: list[dict[str, Any]] = []

    @staticmethod
    def _scope(ctx: Any) -> tuple[str, str, str]:
        if isinstance(ctx, Mapping):
            return str(ctx["operation_id"]), str(ctx["account_id"]), str(ctx["marketplace_id"])
        return str(ctx.operation_id), str(ctx.account_id), str(ctx.marketplace_id)

    @contextmanager
    def _scoped(self, context: Any):
        self._scope(context)
        yield self

    def health(self) -> bool:
        return True

    def get_checkpoint(self, context: Any, provider: str) -> dict[str, Any] | None:
        return self.checkpoints.get((*self._scope(context), provider))

    def save_checkpoint(self, context: Any, provider: str, *, next_token: str | None,
                        status: str, items_seen: int, last_error_code: str | None = None) -> dict[str, Any]:
        row = {"operation_id": self._scope(context)[0], "account_id": self._scope(context)[1],
               "marketplace_id": self._scope(context)[2], "provider": provider,
               "next_token": next_token, "status": status, "items_seen": items_seen,
               "last_error_code": last_error_code}
        self.checkpoints[(*self._scope(context), provider)] = row
        return row

    def create_export(self, context: Any, *, kind: str, payload: Mapping[str, Any], actor_id: str,
                      ttl_seconds: int = 900, idempotency_key: str | None = None, export_id: Any = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        if idempotency_key:
            existing = next((item for item in self.exports if item.get("idempotency_key") == idempotency_key
                             and item["operation_id"] == op), None)
            if existing:
                return dict(existing)
        now = datetime.now(timezone.utc)
        encoded = json.dumps(payload, sort_keys=True, default=str).encode()
        row = {"id": str(export_id or uuid4()), "operation_id": op, "account_id": acc,
               "marketplace_id": mkt, "kind": kind, "payload": json.loads(json.dumps(payload, default=str)),
               "checksum": __import__("hashlib").sha256(encoded).hexdigest(),
               "idempotency_key": idempotency_key, "created_by": actor_id,
               "expires_at": (now + __import__("datetime").timedelta(seconds=ttl_seconds)).isoformat(),
               "created_at": now.isoformat()}
        self.exports.append(row)
        return dict(row)

    def get_export(self, context: Any, export_id: str) -> dict[str, Any] | None:
        scope = self._scope(context)
        return next((dict(item) for item in self.exports if self._scope(item) == scope and item["id"] == str(export_id)), None)

    def list_exports(self, context: Any, *, kind: str | None = None, limit: int = 50, cursor: int = 0) -> dict[str, Any]:
        scope = self._scope(context)
        items = [dict(item) for item in self.exports if self._scope(item) == scope and (kind is None or item["kind"] == kind)]
        return {"items": items[cursor:cursor + limit], "next_cursor": None, "total": len(items), "coverage": "complete"}

    def get_onboarding_session(self, context: Any, *, session_id: str = "default") -> dict[str, Any] | None:
        return self.onboarding.get((*self._scope(context), session_id))

    def save_onboarding_session(self, context: Any, *, session_id: str = "default",
                                state: Mapping[str, Any], expected_revision: int | None,
                                actor_id: str) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        key = (op, acc, mkt, session_id)
        with self._lock:
            existing = self.onboarding.get(key)
            if expected_revision is None:
                if existing is not None:
                    raise ConflictError("Sessão já iniciada.")
            elif existing is None or existing["revision"] != expected_revision:
                raise ConflictError("Conflito de revisão.")
            row = {
                "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "session_id": session_id, "state": json.loads(json.dumps(state)),
                "revision": int(state["revision"]), "status": str(state["status"]),
                "updated_by": actor_id, "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            self.onboarding[key] = row
            return row

    def create_product(self, context: Any, *, name: str, asin: str | None = None, sku: str | None = None,
                       currency: str | None = None, attributes: Mapping[str, Any] | None = None,
                       observed: Mapping[str, Any] | None = None, idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            if idempotency_key and (op, idempotency_key) in self.idempotency:
                return self.idempotency[(op, idempotency_key)]
            now = datetime.now(timezone.utc).isoformat()
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "name": name, "asin": asin, "sku": sku, "currency": currency,
                "attributes": dict(attributes or {}), "observed": dict(observed or {}),
                "archived": False, "version": 1, "created_at": now, "updated_at": now,
            }
            self.products.append(row)
            if idempotency_key:
                self.idempotency[(op, idempotency_key)] = row
            return row

    def get_product(self, context: Any, product_id: str) -> dict[str, Any] | None:
        scope = self._scope(context)
        return next((p for p in self.products if self._scope(p) == scope and p["id"] == str(product_id)), None)

    def list_products(self, context: Any, *, include_archived: bool = False) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [p for p in self.products if self._scope(p) == scope and (include_archived or not p["archived"])]

    def create_case(self, context: Any, *, report: str, hypothesis: str,
                    scope: Mapping[str, Any] | None = None,
                    evidence_refs: list[str] | None = None,
                    idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            if idempotency_key and (op, idempotency_key) in self.idempotency:
                return self.idempotency[(op, idempotency_key)]
            now = datetime.now(timezone.utc).isoformat()
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "report": report, "hypothesis": hypothesis,
                "scope": dict(scope or {}), "evidence_refs": list(evidence_refs or []),
                "status": "detected",
                "verified": False, "version": 1, "created_at": now, "updated_at": now,
            }
            self.cases.append(row)
            if idempotency_key:
                self.idempotency[(op, idempotency_key)] = row
            return row

    def get_case(self, context: Any, case_id: str) -> dict[str, Any] | None:
        scope = self._scope(context)
        return next((c for c in self.cases if self._scope(c) == scope and c["id"] == str(case_id)), None)

    def list_cases(self, context: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [c for c in self.cases if self._scope(c) == scope]

    def update_case(self, context: Any, case_id: str, *, expected_version: int, status: str, verified: bool | None = None) -> dict[str, Any]:
        with self._lock:
            case = self.get_case(context, case_id)
            if not case or case["version"] != expected_version:
                raise ConflictError()
            case["status"] = status
            if verified is not None:
                case["verified"] = verified
            case["version"] += 1
            case["updated_at"] = datetime.now(timezone.utc).isoformat()
            return dict(case)

    def ensure_tasks(self, context: Any, *, case_id: str, tasks: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            created: list[dict[str, Any]] = []
            for item in tasks:
                tid = str(item.get("id") or uuid4())
                existing = next((t for t in self.tasks if t["id"] == tid), None)
                if existing:
                    created.append(existing)
                    continue
                now = datetime.now(timezone.utc).isoformat()
                row = {
                    "id": tid, "case_id": str(case_id), "operation_id": op, "account_id": acc,
                    "marketplace_id": mkt, "title": item["title"], "assignee": item["assignee"],
                    "criterion": item["criterion"], "status": "todo", "priority": 0,
                    "depends_on": [], "version": 1, "created_at": now, "updated_at": now,
                }
                self.tasks.append(row)
                created.append(row)
            return created

    def create_task(self, context: Any, *, case_id: str, title: str, assignee: str, criterion: str,
                    priority: int = 0, depends_on: list[str] | tuple[str, ...] = (),
                    idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            now = datetime.now(timezone.utc).isoformat()
            row = {
                "id": str(uuid4()), "case_id": str(case_id), "operation_id": op, "account_id": acc,
                "marketplace_id": mkt, "title": title, "assignee": assignee,
                "criterion": criterion, "status": "todo", "priority": priority,
                "depends_on": list(depends_on), "version": 1, "created_at": now, "updated_at": now,
            }
            self.tasks.append(row)
            return dict(row)

    def list_tasks(self, context: Any, *, case_id: str | None = None) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [t for t in self.tasks if self._scope(t) == scope and (case_id is None or t["case_id"] == str(case_id))]

    def update_task(
        self,
        context: Any,
        task_id: str,
        *,
        expected_version: int,
        status: str | None = None,
        assignee: str | None = None,
    ) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            task = next((t for t in self.tasks if self._scope(t) == scope and t["id"] == str(task_id)), None)
            if not task or task["version"] != expected_version:
                raise ConflictError()
            if status is not None:
                task["status"] = status
            if assignee is not None:
                task["assignee"] = assignee
            task["version"] += 1
            task["updated_at"] = datetime.now(timezone.utc).isoformat()
            return dict(task)

    def create_evidence(self, context: Any, *, source_type: str, source_ref: str, checksum: str,
                        classification: str, observed_at: datetime, collected_at: datetime,
                        metadata: Mapping[str, Any] | None = None, idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            if idempotency_key and (op, idempotency_key) in self.idempotency:
                return self.idempotency[(op, idempotency_key)]
            existing = next((e for e in self.evidences if e["operation_id"] == op and e["checksum"] == checksum), None)
            if existing:
                return existing
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "source_type": source_type, "source_ref": source_ref, "checksum": checksum,
                "classification": classification, "status": "active",
                "observed_at": observed_at.isoformat(), "collected_at": collected_at.isoformat(),
                "metadata": json.loads(json.dumps(metadata or {}, default=str)), "version": 1,
            }
            self.evidences.append(row)
            if idempotency_key:
                self.idempotency[(op, idempotency_key)] = row
            return row

    def list_evidences(self, context: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [e for e in self.evidences if self._scope(e) == scope]

    def download_evidence(self, context: Any, evidence_id: str) -> tuple[bytes, str, str, str]:
        item = next((e for e in self.list_evidences(context) if e["id"] == str(evidence_id)), None)
        if not item:
            raise DomainError("evidence_not_found", "Evidência não encontrada no contexto autorizado.")
        metadata = item.get("metadata", {})
        if item.get("status") == "quarantined" or metadata.get("quarantined") is True:
            raise DomainError("evidence_quarantined", "Evidência em quarentena não pode ser baixada.")
        content = metadata.get("content_base64")
        if not isinstance(content, str) or not content:
            raise DomainError("evidence_content_not_found", "Evidência não possui arquivo anexado para download.")
        return base64.b64decode(content), str(metadata.get("content_type", "application/octet-stream")), str(metadata.get("filename", item.get("source_ref", "evidence.bin"))), item["checksum"]

    def create_proposal(self, context: Any, *, case_id: str, offer_ref: str, revision: int,
                        payload: Mapping[str, Any], idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            if idempotency_key and (op, idempotency_key) in self.idempotency:
                return self.idempotency[(op, idempotency_key)]
            row = {
                "id": str(uuid4()), "case_id": str(case_id), "operation_id": op, "account_id": acc,
                "marketplace_id": mkt, "offer_ref": offer_ref, "revision": revision,
                "payload": json.loads(json.dumps(payload, default=str)), "status": "draft",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self.proposals.append(row)
            if idempotency_key:
                self.idempotency[(op, idempotency_key)] = row
            return row

    def list_proposals(self, context: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [p for p in self.proposals if self._scope(p) == scope]

    def create_proposal_revision(self, context: Any, proposal_id: str, *, expected_revision: int,
                                 payload: Mapping[str, Any], idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            existing = next((p for p in self.proposals if p["id"] == str(proposal_id) and p["revision"] == expected_revision and self._scope(p) == (op, acc, mkt)), None)
            if not existing:
                raise ConflictError("Revisão esperada não encontrada.")
            row = {
                "id": str(proposal_id), "case_id": existing["case_id"], "operation_id": op, "account_id": acc,
                "marketplace_id": mkt, "offer_ref": existing["offer_ref"], "revision": expected_revision + 1,
                "supersedes_id": str(proposal_id),
                "payload": json.loads(json.dumps(payload, default=str)), "status": "draft",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self.proposals.append(row)
            return row

    def list_knowledge_rules(self, context: Any, *, rule_ref: str | None = None,
                             status: str | None = None, latest_only: bool = True) -> list[dict[str, Any]]:
        scope = self._scope(context)
        items = [r for r in self.rules if self._scope(r) == scope]
        if rule_ref:
            items = [r for r in items if r["rule_ref"] == rule_ref]
        if latest_only:
            latest: dict[str, dict[str, Any]] = {}
            for item in items:
                prev = latest.get(item["rule_ref"])
                if prev is None or item["revision"] > prev["revision"]:
                    latest[item["rule_ref"]] = item
            items = list(latest.values())
        if status:
            items = [r for r in items if r["status"] == status]
        return items

    def create_knowledge_rule(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "rule_ref": kwargs["rule_ref"], "revision": 1, "supersedes_id": None,
                "source_ref": kwargs.get("source_ref"), "source_kind": kwargs["source_kind"],
                "consulted_at": kwargs["consulted_at"].isoformat() if hasattr(kwargs["consulted_at"], "isoformat") else str(kwargs["consulted_at"]),
                "scope": dict(kwargs.get("scope") or {}), "status": kwargs["status"],
                "summary": kwargs["summary"], "support_refs": list(kwargs.get("support_refs") or []),
                "affected_decisions": list(kwargs.get("affected_decisions") or []),
                "reassessment_required": False, "created_by": kwargs.get("actor_id", "op"), "version": 1,
            }
            self.rules.append(row)
            return dict(row)

    def create_knowledge_rule_revision(self, context: Any, rule_id: str, **kwargs: Any) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            prev = next((r for r in self.rules if r["id"] == str(rule_id) and self._scope(r) == (op, acc, mkt)), None)
            if not prev or prev["revision"] != kwargs["expected_revision"]:
                raise ConflictError("Conflito de revisão na regra.")
            row = {
                **prev, "id": str(uuid4()), "revision": prev["revision"] + 1, "supersedes_id": prev["id"],
                "source_ref": kwargs.get("source_ref"), "source_kind": kwargs["source_kind"],
                "consulted_at": kwargs["consulted_at"].isoformat() if hasattr(kwargs["consulted_at"], "isoformat") else str(kwargs["consulted_at"]),
                "scope": dict(kwargs.get("scope") or {}), "status": kwargs["status"],
                "summary": kwargs["summary"], "support_refs": list(kwargs.get("support_refs") or []),
                "affected_decisions": list(kwargs.get("affected_decisions") or []),
                "reassessment_required": bool(kwargs.get("affected_decisions")),
            }
            self.rules.append(row)
            return dict(row)

    def retire_knowledge_rule(self, context: Any, rule_id: str, **kwargs: Any) -> dict[str, Any]:
        return self.create_knowledge_rule_revision(
            context, rule_id, expected_revision=kwargs["expected_revision"], source_ref=None,
            source_kind="business", consulted_at=datetime.now(timezone.utc), scope={}, status="retired",
            summary="Aposentada", support_refs=[], affected_decisions=[],
        )

    def prepare_publication_attempt(self, context: Any, *, proposal_id: str, revision: int, payload: Mapping[str, Any],
                                    idempotency_key: str, actor_id: str) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            now = datetime.now(timezone.utc).isoformat()
            row = {
                "id": str(uuid4()), "proposal_id": str(proposal_id), "operation_id": op,
                "account_id": acc, "marketplace_id": mkt, "revision": revision,
                "payload": json.loads(json.dumps(payload, default=str)),
                "payload_hash": canonical_payload_hash(payload), "status": "prepared",
                "external_reference": None, "verification": {}, "version": 1,
                "created_at": now, "updated_at": now,
            }
            self.publications.append(row)
            return dict(row)

    def list_publication_attempts(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [p for p in self.publications if self._scope(p) == scope and (proposal_id is None or p["proposal_id"] == str(proposal_id))]

    def send_publication_attempt(self, context: Any, attempt_id: str, *, expected_version: int, idempotency_key: str) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            row = next((p for p in self.publications if self._scope(p) == scope and p["id"] == str(attempt_id)), None)
            if not row or row["version"] != expected_version:
                raise ConflictError()
            row["status"] = "sent_assisted"
            row["version"] += 1
            row["updated_at"] = datetime.now(timezone.utc).isoformat()
            return dict(row)

    def reconcile_publication_attempt(self, context: Any, attempt_id: str, *, expected_version: int, outcome: str,
                                        external_reference: str | None = None, verification: Mapping[str, Any] | None = None) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            row = next((p for p in self.publications if self._scope(p) == scope and p["id"] == str(attempt_id)), None)
            if not row or row["version"] != expected_version:
                raise ConflictError()
            row["status"] = outcome
            row["external_reference"] = external_reference
            row["verification"] = dict(verification or {})
            row["version"] += 1
            row["updated_at"] = datetime.now(timezone.utc).isoformat()
            return dict(row)

    def list_proposal_evidence(self, context: Any, proposal_id: str, *, revision: int) -> list[dict[str, Any]]:
        scope = self._scope(context)
        linked = {pe["evidence_id"] for pe in self.proposal_evidence
                  if pe["proposal_id"] == str(proposal_id) and pe["revision"] == revision and self._scope(pe) == scope}
        return [e for e in self.list_evidences(context) if e["id"] in linked]

    def list_approvals(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [a for a in self.approvals if self._scope(a) == scope and (proposal_id is None or a["proposal_id"] == str(proposal_id))]

    def record_approval(self, context: Any, proposal_id: str, *, revision: int, payload: Mapping[str, Any],
                        actor_id: str, decision: str, reason: str | None = None,
                        idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            proposal = next((p for p in self.proposals if p["id"] == str(proposal_id) and self._scope(p) == (op, acc, mkt)), None)
            if not proposal:
                raise DomainError("proposal_not_found", "Proposta não encontrada.")
            row = {
                "id": str(uuid4()), "proposal_id": str(proposal_id), "operation_id": op,
                "account_id": acc, "marketplace_id": mkt, "revision": revision,
                "payload_hash": canonical_payload_hash(payload), "decision": decision,
                "actor_id": actor_id, "reason": reason,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self.approvals.append(row)
            proposal["status"] = decision
            return row

    def get_pause(self, context: Any) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        return dict(self.pause_barriers.get((op, acc, mkt), {
            "operation_id": op, "account_id": acc, "marketplace_id": mkt,
            "status": "running", "generation": 0, "version": 1,
            "requested_by": None, "reason": None, "requested_at": None,
            "paused_at": None, "resumed_at": None,
        }))

    def request_pause(self, context: Any, *, actor_id: str, reason: str) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            cur = self.get_pause(context)
            cur.update({"status": "requested", "requested_by": actor_id, "reason": reason,
                        "requested_at": datetime.now(timezone.utc).isoformat(), "version": cur["version"] + 1})
            self.pause_barriers[(op, acc, mkt)] = cur
            return dict(cur)

    def confirm_pause(self, context: Any, *, actor_id: str, expected_version: int) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            cur = self.get_pause(context)
            if cur["version"] != expected_version:
                raise ConflictError()
            cur.update({"status": "paused", "generation": cur["generation"] + 1,
                        "paused_at": datetime.now(timezone.utc).isoformat(), "version": cur["version"] + 1})
            self.pause_barriers[(op, acc, mkt)] = cur
            return dict(cur)

    def resume_pause(self, context: Any, *, actor_id: str, expected_version: int) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            cur = self.get_pause(context)
            if cur["version"] != expected_version:
                raise ConflictError()
            cur.update({"status": "running", "resumed_at": datetime.now(timezone.utc).isoformat(),
                        "version": cur["version"] + 1})
            self.pause_barriers[(op, acc, mkt)] = cur
            return dict(cur)

    def prepare_execution(self, context: Any, *, proposal_id: str, revision: int, payload: Mapping[str, Any],
                          idempotency_key: str, mode: str = "assisted", autonomy_rule_id: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            if (op, idempotency_key) in self.idempotency:
                return self.idempotency[(op, idempotency_key)]
            now = datetime.now(timezone.utc).isoformat()
            row = {
                "id": str(uuid4()), "proposal_id": str(proposal_id), "operation_id": op,
                "account_id": acc, "marketplace_id": mkt, "revision": revision,
                "payload": json.loads(json.dumps(payload, default=str)),
                "payload_hash": canonical_payload_hash(payload), "status": "prepared",
                "mode": mode, "autonomy_rule_id": autonomy_rule_id, "idempotency_key": idempotency_key, "sent_at": None,
                "confirmed_at": None, "external_reference": None, "verification": {},
                "version": 1, "created_at": now, "updated_at": now,
            }
            self.executions.append(row)
            self.idempotency[(op, idempotency_key)] = row
            return row

    def list_executions(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [e for e in self.executions if self._scope(e) == scope and (proposal_id is None or e["proposal_id"] == str(proposal_id))]

    def send_execution(self, context: Any, execution_id: str, *, expected_version: int, idempotency_key: str) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            row = next((e for e in self.executions if self._scope(e) == scope and e["id"] == str(execution_id)), None)
            if not row or row["version"] != expected_version:
                raise ConflictError()
            row["status"] = "sent_assisted"
            row["sent_at"] = datetime.now(timezone.utc).isoformat()
            row["version"] += 1
            row["updated_at"] = row["sent_at"]
            return dict(row)

    def reconcile_execution(self, context: Any, execution_id: str, *, expected_version: int, outcome: str,
                            external_reference: str | None = None, verification: Mapping[str, Any] | None = None) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            row = next((e for e in self.executions if self._scope(e) == scope and e["id"] == str(execution_id)), None)
            if not row or row["version"] != expected_version:
                raise ConflictError()
            row["status"] = outcome
            row["external_reference"] = external_reference
            row["verification"] = dict(verification or {})
            if outcome == "confirmed":
                row["confirmed_at"] = datetime.now(timezone.utc).isoformat()
            row["version"] += 1
            row["updated_at"] = datetime.now(timezone.utc).isoformat()
            return dict(row)

    def append_audit(self, context: Any, *, actor_id: str, actor_type: str, action: str,
                     object_type: str, object_id: str, result: str,
                     correlation_id: str | None = None, metadata: Mapping[str, Any] | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        row = {
            "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
            "actor_id": actor_id, "actor_type": actor_type, "action": action,
            "object_type": object_type, "object_id": str(object_id), "result": result,
            "correlation_id": correlation_id, "metadata": json.loads(json.dumps(metadata or {}, default=str)),
            "occurred_at": datetime.now(timezone.utc).isoformat(),
        }
        self.audits.append(row)
        return row

    def list_audit(self, context: Any, **kwargs: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [a for a in self.audits if self._scope(a) == scope]

    def list_audit_page(self, context: Any, *, limit: int = 50, cursor: str | None = None,
                        result: str | None = None, object_type: str | None = None,
                        object_id: str | None = None, correlation_id: str | None = None) -> dict[str, Any]:
        items = list(reversed(self.list_audit(context)))
        if result:
            items = [i for i in items if i["result"] == result]
        if object_type:
            items = [i for i in items if i["object_type"] == object_type]
        if correlation_id:
            items = [i for i in items if i.get("correlation_id") == correlation_id]
        return {"items": items[:limit], "next_cursor": None, "coverage": "complete"}

    def get_audit_event(self, context: Any, event_id: str) -> dict[str, Any] | None:
        return next((a for a in self.list_audit(context) if a["id"] == str(event_id)), None)

    def record_usage(self, context: Any, *, task_id: str, agent_id: str, units: Any, currency: str,
                     cost: Any = None, cost_status: str = "unknown", period: str = "2026-12",
                     metadata: Mapping[str, Any] | None = None, idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            if idempotency_key and (op, idempotency_key) in self.idempotency:
                return self.idempotency[(op, idempotency_key)]
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "task_id": task_id, "agent_id": agent_id, "units": str(units), "currency": currency,
                "cost": str(cost) if cost is not None else None, "cost_status": cost_status,
                "cost_available": cost is not None and cost_status in {"known", "estimated"},
                "period": period, "cost_domain": "ai", "metadata": dict(metadata or {}),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self.usage_events.append(row)
            if idempotency_key:
                self.idempotency[(op, idempotency_key)] = row
            return dict(row)

    def list_usage(self, context: Any, *, task_id: str | None = None, period: str | None = None, limit: int = 100) -> dict[str, Any]:
        scope = self._scope(context)
        items = [u for u in self.usage_events if self._scope(u) == scope]
        if task_id:
            items = [u for u in items if u["task_id"] == task_id]
        if period:
            items = [u for u in items if u["period"] == period]
        items = items[:limit]
        units_sum = sum(float(u["units"]) for u in items)
        return {
            "items": items,
            "summary": {
                "units": str(int(units_sum) if units_sum.is_integer() else units_sum),
                "total_cost": None,
                "currency": None,
                "cost_status": "unknown",
                "cost_available": False,
                "missing_cost_count": sum(1 for u in items if not u.get("cost_available")),
                "cost_domain": "ai",
                "ads_excluded": True,
            },
        }

    def enqueue_agent_job(self, context: Any, *, specialty: str, payload: Mapping[str, Any],
                          case_id: str | None = None, task_id: str | None = None,
                          agent_version: str = "v1", currency: str = "USD",
                          idempotency_key: str | None = None) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            now = datetime.now(timezone.utc).isoformat()
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "case_id": case_id, "task_id": task_id, "specialty": specialty,
                "agent_version": agent_version, "payload": json.loads(json.dumps(payload, default=str)),
                "status": "queued", "steps": 0, "cost": None, "currency": currency,
                "cost_status": "unknown", "usage_event_id": None, "result": {}, "error": None,
                "version": 1, "created_at": now, "started_at": None, "completed_at": None, "updated_at": now,
            }
            self.agent_jobs.append(row)
            return dict(row)

    def get_agent_job(self, context: Any, job_id: str) -> dict[str, Any] | None:
        scope = self._scope(context)
        return next((dict(j) for j in self.agent_jobs if self._scope(j) == scope and j["id"] == str(job_id)), None)

    def list_agent_jobs(self, context: Any, *, status: str | None = None, case_id: str | None = None) -> list[dict[str, Any]]:
        scope = self._scope(context)
        items = [dict(j) for j in self.agent_jobs if self._scope(j) == scope]
        if status:
            items = [j for j in items if j["status"] == status]
        if case_id:
            items = [j for j in items if j["case_id"] == str(case_id)]
        return items

    def update_agent_job(self, context: Any, job_id: str, *, expected_version: int, status: str,
                         steps: int | None = None, cost: Any = None, cost_status: str | None = None,
                         usage_event_id: str | None = None, result: Mapping[str, Any] | None = None,
                         error: Mapping[str, Any] | None = None, started: bool = False, completed: bool = False) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            row = next((j for j in self.agent_jobs if self._scope(j) == scope and j["id"] == str(job_id)), None)
            if not row or row["version"] != expected_version:
                raise ConflictError()
            now = datetime.now(timezone.utc).isoformat()
            row["status"] = status
            if steps is not None:
                row["steps"] = steps
            if cost_status is not None:
                row["cost_status"] = cost_status
            if usage_event_id is not None:
                row["usage_event_id"] = usage_event_id
            if result is not None:
                row["result"] = json.loads(json.dumps(result, default=str))
            row["error"] = json.loads(json.dumps(error, default=str)) if error is not None else None
            if started and row["started_at"] is None:
                row["started_at"] = now
            if completed:
                row["completed_at"] = now
            row["version"] += 1
            row["updated_at"] = now
            return dict(row)

    def create_access_grant(self, context: Any, *, user_id: str, display_name: str, role: str,
                            token_hash: str, created_by: str) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            existing = next((g for g in self.access_grants if self._scope(g) == (op, acc, mkt) and g["user_id"] == user_id), None)
            now = datetime.now(timezone.utc).isoformat()
            if existing:
                existing.update({"display_name": display_name, "role": role, "token_hash": token_hash,
                                 "active": True, "permissions_version": existing["permissions_version"] + 1,
                                 "revoked_by": None, "revoked_at": None, "version": existing["version"] + 1, "updated_at": now})
                return {k: v for k, v in existing.items() if k != "token_hash"}
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "user_id": user_id, "display_name": display_name, "role": role, "token_hash": token_hash,
                "active": True, "permissions_version": 1, "created_by": created_by,
                "revoked_by": None, "revoked_at": None, "version": 1, "created_at": now, "updated_at": now,
            }
            self.access_grants.append(row)
            return {k: v for k, v in row.items() if k != "token_hash"}

    def list_access_grants(self, context: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [{k: v for k, v in g.items() if k != "token_hash"} for g in self.access_grants if self._scope(g) == scope]

    def find_access_grant_by_token_hash(self, context: Any, token_hash: str) -> dict[str, Any] | None:
        scope = self._scope(context)
        return next((dict(g) for g in self.access_grants if self._scope(g) == scope and g["token_hash"] == token_hash), None)

    def revoke_access_grant(self, context: Any, grant_id: str, *, expected_version: int, revoked_by: str) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            row = next((g for g in self.access_grants if self._scope(g) == scope and g["id"] == str(grant_id)), None)
            if not row or row["version"] != expected_version:
                raise ConflictError()
            now = datetime.now(timezone.utc).isoformat()
            row.update({"active": False, "permissions_version": row["permissions_version"] + 1,
                        "revoked_by": revoked_by, "revoked_at": now, "version": row["version"] + 1, "updated_at": now})
            return {k: v for k, v in row.items() if k != "token_hash"}

    def configure_autonomy_rule(self, context: Any, *, rule_ref: str, action_class: str,
                                min_amount: Any, max_amount: Any, currency: str, created_by: str) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        with self._lock:
            existing = next((r for r in self.autonomy_rules if self._scope(r) == (op, acc, mkt) and r["rule_ref"] == rule_ref), None)
            now = datetime.now(timezone.utc).isoformat()
            if existing:
                existing.update({"action_class": action_class, "min_amount": str(min_amount), "max_amount": str(max_amount),
                                 "currency": currency, "status": "active", "revision": existing["revision"] + 1,
                                 "version": existing["version"] + 1, "updated_at": now})
                return dict(existing)
            row = {
                "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
                "rule_ref": rule_ref, "action_class": action_class, "min_amount": str(min_amount),
                "max_amount": str(max_amount), "currency": currency, "status": "active",
                "revision": 1, "created_by": created_by, "version": 1, "created_at": now, "updated_at": now,
            }
            self.autonomy_rules.append(row)
            return dict(row)

    def list_autonomy_rules(self, context: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [dict(r) for r in self.autonomy_rules if self._scope(r) == scope]

    def revoke_autonomy_rule(self, context: Any, rule_ref: str, *, expected_version: int) -> dict[str, Any]:
        scope = self._scope(context)
        with self._lock:
            row = next((r for r in self.autonomy_rules if self._scope(r) == scope and r["rule_ref"] == rule_ref), None)
            if not row or row["version"] != expected_version:
                raise ConflictError()
            row.update({"status": "revoked", "revision": row["revision"] + 1, "version": row["version"] + 1,
                        "updated_at": datetime.now(timezone.utc).isoformat()})
            return dict(row)

    def record_ops_incident(self, context: Any, *, incident: Mapping[str, Any], created_by: str) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        row = {
            "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
            "incident_id": incident["incident_id"], "severity": incident["severity"], "source": incident["source"],
            "route": incident["route"], "status": incident["status"], "summary": incident["summary"],
            "evidence_refs": list(incident.get("evidence_refs", [])),
            "missing_data": list(incident.get("missing_data", [])),
            "escalation_required": bool(incident.get("escalation_required")),
            "observed_at": incident["observed_at"], "created_by": created_by,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.ops_incidents.append(row)
        return dict(row)

    def list_ops_incidents(self, context: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [dict(i) for i in self.ops_incidents if self._scope(i) == scope]

    def record_restore_gate(self, context: Any, *, backup_ref: str, backup_status: str, restore_status: str,
                            external_state_known: bool, gate: Mapping[str, Any], evaluated_by: str) -> dict[str, Any]:
        op, acc, mkt = self._scope(context)
        row = {
            "id": str(uuid4()), "operation_id": op, "account_id": acc, "marketplace_id": mkt,
            "backup_ref": backup_ref, "backup_status": backup_status, "restore_status": restore_status,
            "external_state_known": external_state_known, "audit_preserved": bool(gate.get("audit_preserved")),
            "gate_status": gate["status"], "blockers": list(gate.get("blockers", [])),
            "evaluated_by": evaluated_by, "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.ops_restore_gates.append(row)
        return dict(row)

    def list_restore_gates(self, context: Any) -> list[dict[str, Any]]:
        scope = self._scope(context)
        return [dict(g) for g in self.ops_restore_gates if self._scope(g) == scope]

    def sweep_retention(self, context: Any, *, dry_run: bool = True) -> dict[str, Any]:
        self._scope(context)
        return {"dry_run": dry_run, "expired_exports_found": 0, "expired_exports_removed": 0,
                "audit_events_preserved": True, "active_evidences_preserved": True}

    def dashboard_snapshot(self, context: Any) -> dict[str, list[dict[str, Any]]]:
        return {
            "products": self.list_products(context),
            "cases": self.list_cases(context),
            "tasks": self.list_tasks(context),
            "proposals": self.list_proposals(context),
            "evidences": self.list_evidences(context),
        }


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class _CDP:
    def __init__(self, ws_url: str):
        self.ws_url = ws_url
        self._id = 0
        self.errors: list[str] = []

    async def __aenter__(self) -> "_CDP":
        self.ws = await websockets.connect(self.ws_url, max_size=10_000_000)
        await self.call("Runtime.enable")
        await self.call("Page.enable")
        await self.call("Network.enable")
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.ws.close()

    async def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._id += 1
        req_id = self._id
        await self.ws.send(json.dumps({"id": req_id, "method": method, "params": params or {}}))
        while True:
            raw = await asyncio.wait_for(self.ws.recv(), timeout=15)
            msg = json.loads(raw)
            if msg.get("method") == "Runtime.exceptionThrown":
                self.errors.append(json.dumps(msg["params"]))
            if msg.get("method") == "Network.loadingFailed":
                self.errors.append("NET_FAIL:" + json.dumps(msg["params"]))
            if msg.get("method") == "Network.responseReceived":
                resp = msg["params"]["response"]
                if "/api/" in resp.get("url", "") and resp.get("status", 200) >= 400:
                    self.errors.append(f"API_{resp['status']}:{resp['url']}")
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise AssertionError(f"CDP error for {method}: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expression: str) -> Any:
        res = await self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in res:
            raise AssertionError(f"JS exception: {res['exceptionDetails']}")
        return res.get("result", {}).get("value")

    async def wait_for(self, predicate_js: str, timeout: float = 8.0) -> Any:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            val = await self.eval(predicate_js)
            if val:
                return val
            await asyncio.sleep(0.1)
        body_text = await self.eval("document.body ? document.body.innerText : ''")
        probe = await self.eval("fetch('/api/health').then(async r => r.status + ':' + await r.text()).catch(e => 'ERR:' + e)")
        raise AssertionError(f"Timed out waiting for: {predicate_js}\nProbe: {probe}\nCDP errors: {self.errors}\nPage text:\n{body_text[:1500]}")


@pytest.mark.e2e
def test_phase1_vertical_flow_and_accessibility_in_real_browser(monkeypatch):
    if not CHROME_PATH.exists() or not DIST_INDEX.exists():
        pytest.skip("Headless Chrome or built dist bundle not available")

    scope = {"operation_id": "op-e2e", "account_id": "A2AKJFWEON4V42", "marketplace_id": "ATVPDKIKX0DER"}
    monkeypatch.setenv("CONTROL_TOWER_PROJECT_ID", scope["operation_id"])
    monkeypatch.setenv("AMAZON_SP_API_SELLER_ID", scope["account_id"])
    monkeypatch.setenv("AMAZON_MARKETPLACE_ID", scope["marketplace_id"])
    monkeypatch.setenv("AUTHORITY_ADMIN_TOKEN", "e2e-admin-token")
    monkeypatch.setenv("AUTHORITY_ADMIN_OPERATIONS", scope["operation_id"])
    monkeypatch.setenv("AUTHORITY_ADMIN_ACCOUNTS", scope["account_id"])
    monkeypatch.setenv("AUTHORITY_ADMIN_MARKETPLACES", scope["marketplace_id"])

    import team_amazon.api_service as service

    class FakeAmazonProvider:
        def __init__(self, settings): pass
        def get_listing(self, sku):
            return {"sku": sku, "summaries": [{"marketplaceId": scope["marketplace_id"], "itemName": "Produto Piloto E2E", "status": ["DISCOVERABLE"]}], "attributes": {"material": "aluminio"}}
        def close(self): pass

    monkeypatch.setattr(service, "AmazonReadClient", FakeAmazonProvider)
    monkeypatch.setattr(service, "generate_listing", lambda product, **kwargs: {
        "status": "draft",
        "authorization_required": True,
        "draft": {
            "title": f"{product['name']} revisado",
            "bullet_points": ["Material validado no dossiê"],
            "description": "Descrição fiel para revisão humana.",
            "backend_search_terms": "termo valido",
            "missing_data": [],
            "review_warnings": ["Confirmar imagens antes da publicação assistida"],
        },
    })

    app_port = _free_port()
    cdp_port = _free_port()
    db = InMemoryE2EDB()
    app = create_app(WorkerPlatform(db))  # type: ignore[arg-type]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=app_port, log_level="warning"))
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    with httpx.Client(trust_env=False) as http:
        for _ in range(50):
            try:
                if http.get(f"http://127.0.0.1:{app_port}/api/health", timeout=1.0).status_code == 200:
                    break
            except Exception:
                time.sleep(0.1)
        else:
            raise AssertionError("FastAPI test server failed to start")
        login_probe = http.post(f"http://127.0.0.1:{app_port}/api/session", json={"authority_token": "e2e-admin-token"}, timeout=2.0)
        assert login_probe.status_code == 200, f"Login probe failed: {login_probe.status_code} {login_probe.text}"

        with tempfile.TemporaryDirectory() as user_dir:
            evidence_path = Path(user_dir) / "e2e-evidence.txt"
            evidence_path.write_text("Evidence downloaded through the authorized browser flow.\n", encoding="utf-8")
            chrome_env = {k: v for k, v in os.environ.items() if k.lower() not in {"http_proxy", "https_proxy", "all_proxy"}}
            chrome = subprocess.Popen(
                [str(CHROME_PATH), "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
                 "--no-proxy-server", f"--remote-debugging-port={cdp_port}", "--remote-allow-origins=*",
                 f"--user-data-dir={user_dir}", f"http://127.0.0.1:{app_port}/"],
                env=chrome_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                ws_url = ""
                for _ in range(40):
                    try:
                        targets = http.get(f"http://127.0.0.1:{cdp_port}/json/list", timeout=1.0).json()
                        page = next((t for t in targets if t.get("type") == "page"), None)
                        if page and page.get("webSocketDebuggerUrl"):
                            ws_url = page["webSocketDebuggerUrl"]
                            break
                    except Exception:
                        time.sleep(0.15)
                assert ws_url, "Chrome CDP page target not found"

                async def scenario() -> None:
                    async with _CDP(ws_url) as cdp:
                        await cdp.call("Page.setDownloadBehavior", {"behavior": "allow", "downloadPath": user_dir})
                        await cdp.wait_for("document.querySelector('.connection-panel button') !== null")

                        # 1. Keyboard popover accessibility: open, verify focus on #authority-token, Escape closes & restores focus
                        await cdp.eval("document.querySelector('.connection-panel button').click()")
                        await cdp.wait_for("document.activeElement && document.activeElement.id === 'authority-token'")
                        await cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
                        await cdp.wait_for("document.querySelector('#connection-popover') === null")
                        await cdp.wait_for("document.activeElement && document.activeElement.closest('.connection-panel') !== null")

                        # 2. Authenticate as admin (has operate + approve)
                        await cdp.eval("document.querySelector('.connection-panel button').click()")
                        await cdp.wait_for("document.querySelector('#authority-token') !== null")
                        await cdp.eval("""(() => {
                            const input = document.querySelector('#authority-token');
                            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                            setter.call(input, 'e2e-admin-token');
                            input.dispatchEvent(new Event('input', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("!document.querySelector('#connection-popover .button-primary').disabled")
                        await cdp.eval("document.querySelector('#connection-popover .button-primary').click()")
                        await cdp.wait_for("document.body.innerText.includes('Sessão conectada')")

                        # Server-backed authorization must still reject a
                        # valid token when the requested operation is outside
                        # its granted context.
                        foreign_status = await cdp.eval("fetch('/api/dashboard?operation_id=foreign-op&account_id=A2AKJFWEON4V42&marketplace_id=ATVPDKIKX0DER', { headers: { Authorization: 'Bearer e2e-admin-token' } }).then(response => response.status)")
                        assert foreign_status == 403, foreign_status
                        # The expected 403 is surfaced by the app's telemetry;
                        # it is an assertion of the security gate, not an
                        # uncaught application failure.
                        cdp.errors.clear()

                        # 3. Create product & check full dossier (US-14-01..04)
                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Produtos')).click()")
                        await cdp.wait_for("document.activeElement && document.activeElement.tagName === 'H1' && document.activeElement.textContent.includes('Produtos')")
                        await cdp.eval("""(() => {
                            const inputs = document.querySelectorAll('form.form-grid input');
                            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                            setter.call(inputs[0], 'Produto Piloto E2E');
                            inputs[0].dispatchEvent(new Event('input', { bubbles: true }));
                            setter.call(inputs[1], 'B000E2E001');
                            inputs[1].dispatchEvent(new Event('input', { bubbles: true }));
                            setter.call(inputs[2], 'SKU-E2E-01');
                            inputs[2].dispatchEvent(new Event('input', { bubbles: true }));
                            inputs[0].form.requestSubmit();
                        })()""")
                        await cdp.wait_for("document.body.innerText.includes('Produto salvo com sucesso') && document.body.innerText.includes('SKU-E2E-01')")
                        await cdp.wait_for("document.querySelector('tbody button.link-button') !== null")
                        await cdp.eval("document.querySelector('tbody button.link-button').click()")
                        await cdp.wait_for("document.body.innerText.includes('Módulos do dossiê') && document.body.innerText.includes('custom_readiness_or_proposal_pending')")
                        # US-41-02 / US-41-04: Incompatible filter operator blocked cleanly without breaking selection
                        await cdp.eval("""(() => {
                            const op = document.getElementById('table-filter-operator');
                            const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set;
                            setter.call(op, 'gt');
                            op.dispatchEvent(new Event('change', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("document.getElementById('table-filter-error') !== null")
                        await cdp.eval("""(() => {
                            const op = document.getElementById('table-filter-operator');
                            const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set;
                            setter.call(op, 'contains');
                            op.dispatchEvent(new Event('change', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("document.getElementById('table-filter-error') === null && document.body.innerText.includes('selecionado(s) nesta consulta')")

                        # 4. Onboarding persisted flow (US-11-01..04)
                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Onboarding')).click()")
                        await cdp.wait_for("document.querySelector('main input[placeholder*=\"visibilidade\"]') !== null")
                        await cdp.eval("""(() => {
                            const input = document.querySelector('main input[placeholder*=\"visibilidade\"]');
                            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                            setter.call(input, 'Explicar baixa visibilidade piloto');
                            input.dispatchEvent(new Event('input', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("!Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Salvar objetivo')).disabled")
                        await cdp.eval("Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Salvar objetivo')).click()")
                        await cdp.wait_for("document.body.innerText.includes('rev 2')")
                        await cdp.eval("""(() => {
                            const sel = document.querySelector('main select');
                            const opt = Array.from(sel.options).find(o => o.value);
                            sel.value = opt.value;
                            sel.dispatchEvent(new Event('change', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("!Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Vincular produto')).disabled")
                        await cdp.eval("Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Vincular produto')).click()")
                        await cdp.wait_for("document.body.innerText.includes('rev 3')")
                        await cdp.eval("Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Mapear fonte')).click()")
                        await cdp.wait_for("document.body.innerText.includes('rev 4')")
                        await cdp.eval("Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Revisar e preparar diagnóstico')).click()")
                        await cdp.wait_for("document.body.innerText.includes('Pronto para iniciar')")

                        # 5. Run diagnostic (US-13-01..02)
                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Diagnósticos')).click()")
                        await cdp.wait_for("document.querySelector('main select') !== null")
                        await cdp.eval("""(() => {
                            const sel = document.querySelector('main select');
                            const opt = Array.from(sel.options).find(o => o.value);
                            sel.value = opt.value;
                            sel.dispatchEvent(new Event('change', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("!Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Iniciar análise')).disabled")
                        await cdp.eval("Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Iniciar análise')).click()")
                        await cdp.wait_for("document.body.innerText.includes('Identificador do caso persistido')")

                        # 6. Listing draft -> Approval -> Assisted execution + reconciliation (US-15 / US-20 / US-08)
                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Studio de listings')).click()")
                        await cdp.wait_for("document.querySelector('main select') !== null")
                        await cdp.eval("""(() => {
                            const sel = document.querySelector('main select');
                            const opt = Array.from(sel.options).find(o => o.value);
                            sel.value = opt.value;
                            sel.dispatchEvent(new Event('change', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("!Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Preparar rascunho')).disabled")
                        await cdp.eval("Array.from(document.querySelectorAll('main button')).find(b => b.textContent.includes('Preparar rascunho')).click()")
                        await cdp.wait_for("document.body.innerText.includes('Texto pronto para revisão humana') && document.body.innerText.includes('Material validado no dossiê')")

                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Aprovações')).click()")
                        await cdp.wait_for("Array.from(document.querySelectorAll('button')).some(b => b.textContent.trim() === 'Comparar')")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Comparar').click()")
                        await cdp.wait_for("document.querySelector('[role=\"dialog\"][aria-modal=\"true\"]') !== null && document.body.innerText.includes('campo(s) alterado(s) entre Antes e Depois')")
                        await cdp.eval("Array.from(document.querySelectorAll('[role=\"dialog\"] button')).find(b => b.textContent.trim() === 'Aprovar').click()")
                        await cdp.wait_for("(() => { const b = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Preparar execução assistida')); return Boolean(b && !b.disabled); })()")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Preparar execução assistida')).click()")
                        await cdp.wait_for("Array.from(document.querySelectorAll('button')).some(b => b.textContent.includes('Enviar assistido'))")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Enviar assistido')).click()")
                        await cdp.wait_for("Array.from(document.querySelectorAll('button')).some(b => b.textContent.trim() === 'Reconciliar')")
                        # US-20-04: Sent execution explains cancellation limit alongside approval history
                        await cdp.wait_for("document.body.innerText.includes('sem prometer desfazer ou cancelar efeito externo já enviado')")
                        await cdp.eval("""(() => {
                            const sel = document.querySelector('.execution-detail select');
                            const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set;
                            setter.call(sel, 'confirmed');
                            sel.dispatchEvent(new Event('change', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("document.querySelector('.execution-detail select').value === 'confirmed'")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Reconciliar').click()")
                        await cdp.wait_for("document.body.innerText.includes('Confirmação registrada no serviço')")
                        # US-21-04 / Exportar execuções native browser download
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Exportar execuções')).click()")
                        await cdp.wait_for("document.body.innerText.includes('Snapshot') && document.body.innerText.includes('validado')")

                        # 7. Human verification, task creation/reassignment & evidence download on /equipe (US-06 / US-13 / US-19)
                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Equipe e tarefas')).click()")
                        await cdp.wait_for("document.body.innerText.includes('Parecer humano')")
                        # Manual case lifecycle is usable from the dashboard and
                        # immediately selects the newly persisted case.
                        await cdp.eval("""(() => {
                            const form = Array.from(document.querySelectorAll('form')).find(f => f.textContent.includes('Abrir caso manual'));
                            const inputs = form.querySelectorAll('input');
                            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                            setter.call(inputs[0], 'Caso E2E de ciclo de vida');
                            inputs[0].dispatchEvent(new Event('input', { bubbles: true }));
                            setter.call(inputs[1], 'Validar transições governadas');
                            inputs[1].dispatchEvent(new Event('input', { bubbles: true }));
                            form.requestSubmit();
                        })()""")
                        await cdp.wait_for("document.body.innerText.includes('Caso E2E de ciclo de vida') && document.body.innerText.includes('Caso ')")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Em investigação').click()")
                        await cdp.wait_for("document.body.innerText.includes('Em investigação')")
                        await cdp.wait_for("document.querySelector('input[type=file]') !== null")
                        document = await cdp.call("DOM.getDocument")
                        file_node = await cdp.call("DOM.querySelector", {"nodeId": document["root"]["nodeId"], "selector": "input[type=file]"})
                        await cdp.call("DOM.setFileInputFiles", {"nodeId": file_node["nodeId"], "files": [str(evidence_path)]})
                        await cdp.wait_for("document.body.innerText.includes('armazenada com SHA-256')")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).filter(b => b.textContent.includes('Baixar arquivo')).at(-1).click()")
                        await cdp.wait_for("document.body.innerText.includes('Download autorizado concluído')")
                        await cdp.eval("""(() => {
                            const form = Array.from(document.querySelectorAll('form')).find(f => f.textContent.includes('Registrar parecer'));
                            const textarea = form.querySelector('textarea');
                            const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
                            setter.call(textarea, 'Evidência real conferida em leitura no piloto.');
                            textarea.dispatchEvent(new Event('input', { bubbles: true }));
                            const cb = form.querySelector('input[type=\"checkbox\"]');
                            cb.click();
                        })()""")
                        await cdp.eval("""(() => {
                            const form = Array.from(document.querySelectorAll('form')).find(f => f.textContent.includes('Registrar parecer'));
                            form.requestSubmit();
                        })()""")
                        await cdp.wait_for("document.body.innerText.includes('Parecer humano registrado')")
                        await cdp.eval("""(() => {
                            const form = Array.from(document.querySelectorAll('form')).find(f => f.textContent.includes('Criar tarefa'));
                            const inputs = form.querySelectorAll('input');
                            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                            setter.call(inputs[0], 'Conferir regra FBA');
                            inputs[0].dispatchEvent(new Event('input', { bubbles: true }));
                            setter.call(inputs[1], 'catalog-specialist');
                            inputs[1].dispatchEvent(new Event('input', { bubbles: true }));
                            setter.call(inputs[2], 'Checklist validado');
                            inputs[2].dispatchEvent(new Event('input', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("!Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Criar tarefa').disabled")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Criar tarefa').click()")
                        await cdp.wait_for("document.body.innerText.includes('Conferir regra FBA')")
                        # Kanban governado: visão por status e movimentação acessível por teclado.
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Visão Kanban').click()")
                        await cdp.wait_for("document.body.innerText.includes('Visão em grade')")
                        await cdp.eval("(() => { const card = document.querySelector('.kanban-grid .task-card'); card.focus(); card.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); })()")
                        await cdp.wait_for("document.body.innerText.includes('Em andamento')")

                        # Enqueue & run persistent agent job inside /equipe -> automatic usage event (GAP-05)
                        await cdp.wait_for("Array.from(document.querySelectorAll('button')).some(b => b.textContent.includes('Enfileirar job de agente'))")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Enfileirar job de agente')).click()")
                        await cdp.wait_for("Array.from(document.querySelectorAll('button')).some(b => b.textContent.trim() === 'Executar job')")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Executar job').click()")
                        await cdp.wait_for("document.body.innerText.includes('evento de uso registrado')")

                        # 8. Knowledge Rules, Dynamic Access, Autonomy, Ops Posture & Audit timeline in /configuracoes (GAP-06 / GAP-12 / US-09-04)
                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Configurações')).click()")
                        await cdp.wait_for("document.body.innerText.includes('Matriz de capacidades') && document.body.innerText.includes('Governança dinâmica de acessos') && document.body.innerText.includes('Operação, incidentes, backup/restore') && document.body.innerText.includes('agent_job:run')")
                        await cdp.eval("""(() => {
                            const form = Array.from(document.querySelectorAll('form')).find(f => f.textContent.includes('Cadastrar regra'));
                            const refInput = form.querySelector('input[placeholder*=\"fba\"]');
                            const textarea = form.querySelector('textarea');
                            const setterIn = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                            const setterTa = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
                            setterIn.call(refInput, 'amazon-us:title-policy');
                            refInput.dispatchEvent(new Event('input', { bubbles: true }));
                            setterTa.call(textarea, 'Não inserir alegações promocionais no título.');
                            textarea.dispatchEvent(new Event('input', { bubbles: true }));
                        })()""")
                        await cdp.wait_for("!Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Cadastrar regra')).disabled")
                        await cdp.eval("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Cadastrar regra')).click()")
                        await cdp.wait_for("document.body.innerText.includes('amazon-us:title-policy')")

                        # Audit correlation detail keeps the selected context,
                        # exposes only the authorized event and restores focus
                        # to its origin after closing.
                        await cdp.wait_for("document.querySelector('.audit-timeline .link-button') !== null && document.body.innerText.includes('desempate estável')")
                        await cdp.eval("document.querySelector('.audit-timeline .link-button').click()")
                        await cdp.wait_for("document.querySelector('.audit-detail') !== null")
                        await cdp.eval("document.querySelector('.audit-detail .button-subtle').click()")
                        await cdp.wait_for("document.querySelector('.audit-detail') === null && document.activeElement && document.activeElement.closest('.audit-timeline') !== null")

                        # 9. Custom studio readiness check in /personalizacao & Automated ARIA audit (GAP-13 / US-17-01..04)
                        await cdp.eval("Array.from(document.querySelectorAll('.nav-link')).find(a => a.textContent.includes('Personalização')).click()")
                        await cdp.wait_for("document.body.innerText.includes('Estúdio e governança Amazon Custom')")
                        a11y = await cdp.eval("""(() => {
                            const hasNav = Boolean(document.querySelector('nav'));
                            const hasMain = Boolean(document.querySelector('main'));
                            const h1Count = document.querySelectorAll('main h1, h1').length;
                            const unlabeledControls = Array.from(document.querySelectorAll('main input, main select, main textarea')).filter(el => {
                                if (el.type === 'hidden') return false;
                                if (el.closest('label')) return false;
                                if (el.id && document.querySelector(`label[for="${el.id}"]`)) return false;
                                return !(el.getAttribute('aria-label') || el.getAttribute('aria-labelledby'));
                            }).length;
                            const unnamedButtons = Array.from(document.querySelectorAll('button')).filter(b => !(b.textContent.trim() || b.getAttribute('aria-label'))).length;
                            return { hasNav, hasMain, h1Count, unlabeledControls, unnamedButtons };
                        })()""")
                        assert a11y == {"hasNav": True, "hasMain": True, "h1Count": 1, "unlabeledControls": 0, "unnamedButtons": 0}, a11y
                        assert cdp.errors == [], f"Uncaught browser JS errors: {cdp.errors}"

                asyncio.run(scenario())
                assert any(path.name.startswith("e2e-evidence") and path.suffix == ".txt" for path in Path(user_dir).iterdir()), "authorized browser download was not written"
            finally:
                chrome.terminate()
                chrome.wait(timeout=5)
    server.should_exit = True
    server_thread.join(timeout=5)
