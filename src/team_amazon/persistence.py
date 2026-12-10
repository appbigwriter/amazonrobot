"""PostgreSQL persistence for the Team Amazon domain.

The adapter is deliberately narrow: every data operation requires an
operation/account/marketplace context, and the database enforces the same
boundary with RLS.  It never reads or prints secret values.  Schema changes
are explicit via ``python -m team_amazon.persistence migrate``; importing this
module or constructing the adapter does not mutate the database.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterator, Mapping
from uuid import UUID, NAMESPACE_URL, uuid4, uuid5

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .contracts import ConflictError, DomainError
from .security import Redactor


SCHEMA = "custom_amazonrobot"
MIGRATION = "001_custom_amazonrobot.sql"
CONNECT_TIMEOUT_SECONDS = 10
STATEMENT_TIMEOUT_MS = 15_000
LOCK_TIMEOUT_MS = 5_000
_NOTIFICATION_CHANNELS = ("internal", "email", "sms", "webhook")
_NOTIFICATION_FREQUENCIES = ("immediate", "digest", "off")
_NOTIFICATION_SEVERITIES = ("info", "notice", "warning", "critical")
_NOTIFICATION_DELIVERY_STATUSES = ("pending", "delivered", "failed", "suppressed", "expired", "unknown")


def _money(value: Any, code: str, *, allow_none: bool = False) -> Decimal | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool):
        raise DomainError(code, "Valor monetário inválido.")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise DomainError(code, "Valor monetário inválido.") from None
    if not result.is_finite() or result < 0:
        raise DomainError(code, "Valor monetário inválido.")
    return result


def _period_values(period_start: str, period_end: str) -> tuple[str, str]:
    if not isinstance(period_start, str) or not isinstance(period_end, str):
        raise DomainError("period_invalid", "Período deve usar datas ISO.")
    try:
        start = datetime.strptime(period_start, "%Y-%m-%d").date()
        end = datetime.strptime(period_end, "%Y-%m-%d").date()
    except ValueError:
        raise DomainError("period_invalid", "Período deve usar datas ISO.") from None
    if end < start:
        raise DomainError("period_invalid", "Período final não pode preceder o inicial.")
    return start.isoformat(), end.isoformat()


def _migration_paths() -> list[Path]:
    migrations_dir = Path(__file__).with_name("migrations")
    return sorted(migrations_dir.glob("*.sql"))


def _migration_path() -> Path:
    return Path(__file__).with_name("migrations") / MIGRATION


def _load_dotenv() -> None:
    """Load local development variables without replacing injected values."""
    candidates = (Path.cwd() / ".env", Path(__file__).parents[2] / ".env")
    for path in candidates:
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key and key not in os.environ:
                os.environ[key] = value.strip().strip('"').strip("'")
        break


def _context_values(context: Any) -> tuple[str, str, str]:
    if isinstance(context, Mapping):
        operation_id, account_id, marketplace_id = (context.get("operation_id"), context.get("account_id"), context.get("marketplace_id"))
    else:
        operation_id, account_id, marketplace_id = (context.operation_id, context.account_id, context.marketplace_id)
    values = tuple(str(value) if value is not None else "" for value in (operation_id, account_id, marketplace_id))
    if not all(values):
        raise DomainError("context_required", "operation_id, account_id e marketplace_id são obrigatórios.")
    return values  # type: ignore[return-value]


def _json(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


def _payload_hash(value: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    """Return a JSON-safe payload and its stable, order-independent hash."""
    normalized = _json(value)
    encoded = json.dumps(normalized, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
    return normalized, hashlib.sha256(encoded).hexdigest()


class PostgresPersistence:
    """Context-bound CRUD and optimistic versioning for the custom schema."""

    def __init__(self, dsn: str | None = None, *, connection: psycopg.Connection | None = None) -> None:
        self._dsn = dsn
        self.conn = connection
        # A WorkerPlatform instance is process-global in the current API. Psycopg
        # connections are not safe for overlapping transaction/cursor use, so
        # serialize a complete scoped transaction until the API moves to a pool.
        self._lock = threading.RLock()

    @classmethod
    def from_env(cls) -> "PostgresPersistence":
        dsn = os.environ.get("DATABASE_URL")
        if not dsn:
            raise RuntimeError("DATABASE_URL is required")
        return cls(dsn)

    def connect(self) -> "PostgresPersistence":
        with self._lock:
            if self.conn is not None and (getattr(self.conn, "closed", False) or getattr(self.conn, "broken", False)):
                try:
                    self.conn.close()
                finally:
                    self.conn = None
            if self.conn is None:
                if not self._dsn:
                    raise RuntimeError("DATABASE_URL is required")
                self.conn = psycopg.connect(
                    self._dsn,
                    autocommit=True,
                    row_factory=dict_row,
                    connect_timeout=CONNECT_TIMEOUT_SECONDS,
                    options=f"-c statement_timeout={STATEMENT_TIMEOUT_MS} -c lock_timeout={LOCK_TIMEOUT_MS}",
                )
                # Set explicitly as well: managed proxies/poolers can discard
                # startup options while accepting the connection.
                with self.conn.transaction():
                    with self.conn.cursor() as cur:
                        cur.execute("SELECT set_config('statement_timeout', %s, false)", (str(STATEMENT_TIMEOUT_MS),))
                        cur.execute("SELECT set_config('lock_timeout', %s, false)", (str(LOCK_TIMEOUT_MS),))
        return self

    def close(self) -> None:
        with self._lock:
            if self.conn is not None:
                self.conn.close()
                self.conn = None

    def __enter__(self) -> "PostgresPersistence":
        return self.connect()

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()

    def health(self) -> bool:
        with self._lock:
            self.connect()
            assert self.conn is not None
            with self.conn.transaction():
                with self.conn.cursor() as cur:
                    cur.execute("SELECT 1 AS ok")
                    row = cur.fetchone()
                    return bool(row and row["ok"] == 1)

    def list_worker_contexts(self) -> list[dict[str, Any]]:
        """Return persisted operation contexts available to the daemon.

        This is intentionally an administrative discovery query used only by
        the worker bootstrap. Runtime jobs remain context-scoped and RLS-bound.
        """
        with self._lock:
            self.connect()
            assert self.conn is not None
            with self.conn.transaction():
                with self.conn.cursor() as cur:
                    try:
                        rows = cur.execute(
                            f"SELECT operation_id,account_id,marketplace_id,language,currency,timezone "
                            f"FROM {SCHEMA}.operation_contexts WHERE active=true ORDER BY operation_id,account_id,marketplace_id"
                        ).fetchall()
                    except psycopg.errors.UndefinedTable:
                        return []
                    return [self._response(row) for row in rows]

    def migrate(self) -> list[str]:
        """Apply packaged migrations only when their checksums are new/changed."""
        applied: list[str] = []
        with self._lock:
            self.connect()
            assert self.conn is not None
            paths = _migration_paths()
            with self.conn.transaction():
                with self.conn.cursor() as cur:
                    # Bootstrap touches only the migration ledger. Already-applied
                    # migrations with matching checksums are skipped.
                    cur.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
                    cur.execute(f"CREATE TABLE IF NOT EXISTS {SCHEMA}.schema_migrations (version text PRIMARY KEY, checksum text, applied_at timestamptz NOT NULL DEFAULT now())")
                    cur.execute(f"ALTER TABLE {SCHEMA}.schema_migrations ADD COLUMN IF NOT EXISTS checksum text")
                    for path in paths:
                        version = path.name
                        sql = path.read_text(encoding="utf-8")
                        checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
                        current = cur.execute(f"SELECT checksum FROM {SCHEMA}.schema_migrations WHERE version=%s", (version,)).fetchone()
                        if current and current["checksum"] == checksum:
                            continue
                        cur.execute(sql)
                        cur.execute(f"INSERT INTO {SCHEMA}.schema_migrations(version,checksum,applied_at) VALUES (%s,%s,now()) ON CONFLICT (version) DO UPDATE SET checksum=EXCLUDED.checksum,applied_at=EXCLUDED.applied_at", (version, checksum))
                        applied.append(version)
        return applied

    @contextmanager
    def _scoped(self, context: Any) -> Iterator[Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._lock:
            self.connect()
            assert self.conn is not None
            with self.conn.transaction():
                with self.conn.cursor() as cur:
                    cur.execute("SELECT set_config('app.operation_id', %s, true), set_config('app.account_id', %s, true), set_config('app.marketplace_id', %s, true)", (operation_id, account_id, marketplace_id))
                    yield cur

    @staticmethod
    def _response(row: Mapping[str, Any]) -> dict[str, Any]:
        return {str(key): _json(value) for key, value in row.items()}

    def _claim_idempotency(self, cur: Any, operation_id: str, account_id: str, marketplace_id: str, key: str | None, resource_type: str, resource_id: UUID, response: dict[str, Any]) -> dict[str, Any] | None:
        if not key:
            return None
        inserted = cur.execute(
            f"INSERT INTO {SCHEMA}.idempotency_keys(operation_id,account_id,marketplace_id,key,resource_type,resource_id,response) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (operation_id,key) DO NOTHING RETURNING resource_id",
            (operation_id, account_id, marketplace_id, key, resource_type, resource_id, Jsonb(response)),
        ).fetchone()
        if inserted:
            return None
        existing = cur.execute(f"SELECT account_id,marketplace_id,response FROM {SCHEMA}.idempotency_keys WHERE operation_id=%s AND key=%s", (operation_id, key)).fetchone()
        if not existing:
            raise ConflictError("Chave de idempotência está em disputa; tente novamente.")
        if existing["account_id"] != account_id or existing["marketplace_id"] != marketplace_id:
            raise DomainError("idempotency_scope_conflict", "Chave de idempotência já pertence a outro contexto.")
        return dict(existing["response"])

    def create_product(self, context: Any, *, name: str, asin: str | None = None, sku: str | None = None, currency: str | None = None, attributes: Mapping[str, Any] | None = None, observed: Mapping[str, Any] | None = None, idempotency_key: str | None = None, product_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        product_id = product_id or uuid4()
        response = {"id": str(product_id), "operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id, "name": name, "asin": asin, "sku": sku, "currency": currency, "attributes": _json(attributes or {}), "observed": _json(observed or {}), "archived": False, "version": 1}
        with self._scoped(context) as cur:
            existing = self._claim_idempotency(cur, operation_id, account_id, marketplace_id, idempotency_key, "product", product_id, response)
            if existing:
                return existing
            cur.execute(f"INSERT INTO {SCHEMA}.products(id,operation_id,account_id,marketplace_id,name,asin,sku,currency,attributes,observed,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (product_id, operation_id, account_id, marketplace_id, name, asin, sku, currency, Jsonb(attributes or {}), Jsonb(observed or {}), idempotency_key))
            self._sync_catalog_offer_in_cur(
                cur, operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id,
                product_id=product_id, name=name, asin=asin, sku=sku, currency=currency or "USD",
                attributes=attributes or {}, observed=observed or {},
            )
            return response

    def get_product(self, context: Any, product_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,name,asin,sku,currency,attributes,observed,archived,version,created_at,updated_at FROM {SCHEMA}.products WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(product_id), operation_id, account_id, marketplace_id)).fetchone()
            return self._response(row) if row else None

    def list_products(self, context: Any, *, include_archived: bool = False) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            query = f"SELECT id,operation_id,account_id,marketplace_id,name,asin,sku,currency,attributes,observed,archived,version,created_at,updated_at FROM {SCHEMA}.products WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND (%s OR NOT archived) ORDER BY created_at,id"
            return [self._response(row) for row in cur.execute(query, (operation_id, account_id, marketplace_id, include_archived)).fetchall()]

    def list_products_page(self, context: Any, *, cursor: str | None = None, limit: int = 50,
                           search: str = "", include_archived: bool = False) -> dict[str, Any]:
        """Return a bounded product page with an opaque offset cursor.

        The cursor is deliberately opaque to clients while remaining stateless for
        the API.  The deterministic created_at/id ordering makes repeated reads
        stable enough for the dashboard; the scope predicates keep tenant data
        isolated before any search is applied.
        """
        operation_id, account_id, marketplace_id = _context_values(context)
        limit = max(1, min(int(limit), 100))
        try:
            offset = int(base64.urlsafe_b64decode((cursor or "").encode() + b"=" * (-len(cursor or "") % 4)).decode() or "0") if cursor else 0
        except (ValueError, UnicodeDecodeError, base64.binascii.Error) as exc:
            raise DomainError("invalid_cursor", "Cursor de produtos inválido.") from exc
        offset = max(0, offset)
        term = (search or "").strip()
        with self._scoped(context) as cur:
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s AND (%s OR NOT archived)"
            params: list[Any] = [operation_id, account_id, marketplace_id, include_archived]
            if term:
                where += " AND (name ILIKE %s OR COALESCE(asin,'') ILIKE %s OR COALESCE(sku,'') ILIKE %s)"
                like = f"%{term}%"
                params.extend([like, like, like])
            count_row = cur.execute(f"SELECT COUNT(*) AS total FROM {SCHEMA}.products WHERE {where}", params).fetchone()
            if count_row is None:
                total = 0
            elif isinstance(count_row, Mapping):
                total = count_row.get("total", 0)
            else:
                total = count_row[0]
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,name,asin,sku,currency,attributes,observed,archived,version,created_at,updated_at FROM {SCHEMA}.products WHERE {where} ORDER BY created_at,id LIMIT %s OFFSET %s",
                [*params, limit + 1, offset],
            ).fetchall()
            has_more = len(rows) > limit
            items = [self._response(row) for row in rows[:limit]]
        next_cursor = None
        if has_more:
            next_cursor = base64.urlsafe_b64encode(str(offset + limit).encode()).decode().rstrip("=")
        return {"items": items, "next_cursor": next_cursor, "total": int(total), "limit": limit}

    def update_product(self, context: Any, product_id: UUID | str, *, expected_version: int, name: str | None = None, archived: bool | None = None, asin: str | None = None, sku: str | None = None, currency: str | None = None, attributes: Mapping[str, Any] | None = None, observed: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        changes = [("name", name), ("archived", archived), ("asin", asin), ("sku", sku), ("currency", currency), ("attributes", Jsonb(attributes) if attributes is not None else None), ("observed", Jsonb(observed) if observed is not None else None)]
        supplied = [(column, value) for column, value in changes if value is not None]
        if not supplied:
            raise DomainError("no_changes", "Nenhuma alteração fornecida.")
        assignments = ",".join(f"{column}=%s" for column, _ in supplied)
        values = [value for _, value in supplied] + [str(product_id), operation_id, account_id, marketplace_id, expected_version]
        with self._scoped(context) as cur:
            row = cur.execute(f"UPDATE {SCHEMA}.products SET {assignments}, version=version+1, updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,operation_id,account_id,marketplace_id,name,asin,sku,currency,attributes,observed,archived,version,created_at,updated_at", values).fetchone()
            if not row:
                raise ConflictError()
            updated = self._response(row)
            self._sync_catalog_offer_in_cur(
                cur, operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id,
                product_id=updated["id"], name=updated["name"], asin=updated.get("asin"), sku=updated.get("sku"),
                currency=updated.get("currency") or "USD", attributes=updated.get("attributes") or {},
                observed=updated.get("observed") or {},
            )
            return updated

    def archive_product(self, context: Any, product_id: UUID | str, *, expected_version: int) -> dict[str, Any]:
        return self.update_product(context, product_id, expected_version=expected_version, archived=True)

    def archive_products(self, context: Any, *, items: list[Mapping[str, Any]], idempotency_key: str | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        archived: list[dict[str, Any]] = []
        conflicts: list[dict[str, Any]] = []
        with self._scoped(context) as cur:
            for item in items:
                product_id = str(item.get("product_id", ""))
                expected_version = int(item.get("expected_version", 1))
                row = cur.execute(
                    f"UPDATE {SCHEMA}.products SET archived=TRUE, version=version+1, updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s AND NOT archived RETURNING id,operation_id,account_id,marketplace_id,name,asin,sku,currency,attributes,observed,archived,version,created_at,updated_at",
                    (product_id, operation_id, account_id, marketplace_id, expected_version),
                ).fetchone()
                if row:
                    archived.append(self._response(row))
                else:
                    conflicts.append({"product_id": product_id, "reason": "conflict_or_not_found"})
        return {"status": "partial" if conflicts else "completed", "items": archived, "conflicts": conflicts,
                "requested": len(items), "external_mutation": False, "idempotency_key": idempotency_key}

    def _normalize_case_scope(self, cur: Any, *, scope: Mapping[str, Any] | None,
                              evidence_refs: list[str] | None, operation_id: str,
                              account_id: str, marketplace_id: str) -> tuple[dict[str, Any], list[str]]:
        raw_scope = dict(scope or {})
        raw_products = raw_scope.get("product_ids") or raw_scope.get("products") or []
        if not isinstance(raw_products, (list, tuple)):
            raise DomainError("case_scope_invalid", "product_ids do caso deve ser uma lista.")
        product_ids = list(dict.fromkeys(str(value).strip() for value in raw_products if str(value).strip()))
        if product_ids:
            rows = cur.execute(
                f"SELECT id FROM {SCHEMA}.products WHERE id=ANY(%s) AND operation_id=%s AND account_id=%s AND marketplace_id=%s",
                (product_ids, operation_id, account_id, marketplace_id),
            ).fetchall()
            if len(rows) != len(product_ids):
                raise DomainError("case_product_scope_denied", "Um produto do escopo não pertence ao contexto autorizado.")
        period = raw_scope.get("period")
        normalized_period: dict[str, str] | None = None
        if period is not None:
            if not isinstance(period, Mapping):
                raise DomainError("case_period_invalid", "O período do caso deve conter início e fim.")
            start = period.get("from", period.get("start"))
            end = period.get("to", period.get("end"))
            if start is None or end is None:
                raise DomainError("case_period_invalid", "O período do caso deve conter início e fim.")
            start_value, end_value = _period_values(str(start), str(end))
            normalized_period = {"from": start_value, "to": end_value}
        clean_evidence = list(dict.fromkeys(str(value).strip() for value in (evidence_refs or []) if str(value).strip()))
        if clean_evidence:
            rows = cur.execute(
                f"SELECT id FROM {SCHEMA}.evidences WHERE id=ANY(%s) AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND status='active'",
                (clean_evidence, operation_id, account_id, marketplace_id),
            ).fetchall()
            if len(rows) != len(clean_evidence):
                raise DomainError("case_evidence_scope_denied", "Uma evidência do caso não pertence ao contexto ou está inativa.")
        normalized_scope = {"product_ids": product_ids}
        if normalized_period is not None:
            normalized_scope["period"] = normalized_period
        return normalized_scope, clean_evidence

    def create_case(self, context: Any, *, report: str, hypothesis: str,
                    scope: Mapping[str, Any] | None = None, evidence_refs: list[str] | None = None,
                    idempotency_key: str | None = None, case_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        case_id = case_id or uuid4()
        with self._scoped(context) as cur:
            normalized_scope, clean_evidence = self._normalize_case_scope(
                cur, scope=scope, evidence_refs=evidence_refs,
                operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id,
            )
            response = {"id": str(case_id), "operation_id": operation_id, "account_id": account_id,
                        "marketplace_id": marketplace_id, "report": report, "hypothesis": hypothesis,
                        "scope": normalized_scope, "evidence_refs": clean_evidence, "workflow": {},
                        "status": "detected", "verified": False, "version": 1}
            existing = self._claim_idempotency(cur, operation_id, account_id, marketplace_id, idempotency_key, "case", case_id, response)
            if existing:
                return existing
            cur.execute(f"INSERT INTO {SCHEMA}.cases(id,operation_id,account_id,marketplace_id,report,hypothesis,scope,evidence_refs,workflow,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (case_id, operation_id, account_id, marketplace_id, report, hypothesis, Jsonb(normalized_scope), Jsonb(clean_evidence), Jsonb({}), idempotency_key))
            return response

    def update_case(self, context: Any, case_id: UUID | str, *, expected_version: int, status: str, verified: bool | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"UPDATE {SCHEMA}.cases SET status=%s,verified=COALESCE(%s,verified),version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,operation_id,account_id,marketplace_id,report,hypothesis,scope,evidence_refs,workflow,status,verified,version,created_at,updated_at", (status, verified, str(case_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not row:
                raise ConflictError()
            return self._response(row)

    def get_case(self, context: Any, case_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,report,hypothesis,scope,evidence_refs,workflow,status,verified,version,created_at,updated_at FROM {SCHEMA}.cases WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(case_id), operation_id, account_id, marketplace_id)).fetchone()
            return self._response(row) if row else None

    def list_cases(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,report,hypothesis,scope,evidence_refs,workflow,status,verified,version,created_at,updated_at FROM {SCHEMA}.cases WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,id", (operation_id, account_id, marketplace_id)).fetchall()
            return [self._response(row) for row in rows]

    def prioritize_case_task(self, context: Any, case_id: UUID | str, *, task_id: UUID | str,
                             expected_version: int, impact: float, urgency: float,
                             confidence: float, cost: float, effort: float,
                             criticality: float = 0.0, actor_id: str,
                             correlation_id: str) -> dict[str, Any]:
        from .case_lifecycle import CaseLifecycleError, prioritize_case_task as score_task
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            case_row = cur.execute(f"SELECT id,report,hypothesis,status,version,scope,evidence_refs,workflow FROM {SCHEMA}.cases WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(case_id), operation_id, account_id, marketplace_id)).fetchone()
            if not case_row:
                raise DomainError("case_not_found", "Caso não encontrado.")
            tasks = cur.execute(f"SELECT id,title,assignee,criterion,status,priority,depends_on,version FROM {SCHEMA}.tasks WHERE case_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,id", (str(case_id), operation_id, account_id, marketplace_id)).fetchall()
            case = {"case_id": str(case_id), "status": case_row["status"], "version": int(case_row["version"]),
                    "context": {"operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id},
                    "tasks": [{"task_id": str(item["id"]), "title": item["title"], "assignee": item["assignee"], "criterion": item["criterion"], "status": item["status"], "priority": item["priority"], "depends_on": [str(value) for value in (item["depends_on"] or [])]} for item in tasks],
                    "events": list((case_row["workflow"] or {}).get("events", []))}
            try:
                result = score_task(case, task_id=str(task_id), expected_version=expected_version, impact=impact,
                                    urgency=urgency, confidence=confidence, cost=cost, effort=effort,
                                    criticality=criticality, actor_id=actor_id, correlation_id=correlation_id)
            except CaseLifecycleError as exc:
                raise DomainError(exc.code, f"Priorização inválida: {exc.code}") from exc
            selected = next(item for item in result["tasks"] if item["task_id"] == str(task_id))
            cur.execute(f"UPDATE {SCHEMA}.tasks SET priority=%s,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (selected["priority"], str(task_id), operation_id, account_id, marketplace_id))
            workflow = dict(case_row["workflow"] or {})
            workflow["events"] = result["events"]
            workflow["last_priority"] = {"task_id": str(task_id), "score": selected["priority_score"], "inputs": selected["priority_inputs"]}
            row = cur.execute(f"UPDATE {SCHEMA}.cases SET workflow=%s,version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,operation_id,account_id,marketplace_id,report,hypothesis,scope,evidence_refs,workflow,status,verified,version,created_at,updated_at", (Jsonb(workflow), str(case_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not row:
                raise ConflictError()
            return {"case": self._response(row), "task": selected, "event": result["events"][-1], "external_mutation": False}

    def record_case_recurrence(self, context: Any, case_id: UUID | str, *, recurrence_key: str,
                               reason: str, evidence_refs: list[str], expected_version: int,
                               actor_id: str, correlation_id: str) -> dict[str, Any]:
        from .case_lifecycle import CaseLifecycleError, record_case_recurrence as record_recurrence
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT id,report,hypothesis,status,version,scope,evidence_refs,workflow FROM {SCHEMA}.cases WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(case_id), operation_id, account_id, marketplace_id)).fetchone()
            if not row:
                raise DomainError("case_not_found", "Caso não encontrado.")
            workflow = dict(row["workflow"] or {})
            case = {"case_id": str(case_id), "status": row["status"], "version": int(row["version"]),
                    "context": {"operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id},
                    "recurrences": list(workflow.get("recurrences", [])), "evidence_links": [{"evidence_id": ref, "status": "active"} for ref in (row["evidence_refs"] or [])]}
            try:
                result = record_recurrence(case, recurrence_key=recurrence_key, reason=reason, evidence_refs=evidence_refs,
                                           expected_version=expected_version, actor_id=actor_id, correlation_id=correlation_id)
            except CaseLifecycleError as exc:
                raise DomainError(exc.code, f"Recorrência inválida: {exc.code}") from exc
            if result.get("deduplicated_recurrence"):
                return {"case": self._response(row), "recurrence": next(item for item in result["recurrences"] if item["recurrence_key"] == recurrence_key), "deduplicated": True, "external_mutation": False}
            workflow["recurrences"] = result["recurrences"]
            workflow["events"] = result["events"]
            saved = cur.execute(f"UPDATE {SCHEMA}.cases SET workflow=%s,version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,operation_id,account_id,marketplace_id,report,hypothesis,scope,evidence_refs,workflow,status,verified,version,created_at,updated_at", (Jsonb(workflow), str(case_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not saved:
                raise ConflictError()
            return {"case": self._response(saved), "recurrence": result["recurrences"][-1], "event": result["events"][-1], "deduplicated": False, "external_mutation": False}

    def create_task(self, context: Any, *, case_id: UUID | str, title: str, assignee: str, criterion: str, priority: int = 0, depends_on: list[str] | None = None, idempotency_key: str | None = None, task_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        task_id = task_id or uuid4()
        response = {"id": str(task_id), "case_id": str(case_id), "operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id, "title": title, "assignee": assignee, "criterion": criterion, "status": "todo", "priority": priority, "depends_on": list(depends_on or []), "version": 1}
        with self._scoped(context) as cur:
            parent = cur.execute(f"SELECT id FROM {SCHEMA}.cases WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(case_id), operation_id, account_id, marketplace_id)).fetchone()
            if not parent:
                raise DomainError("parent_context_denied", "Caso não pertence ao contexto autorizado.")
            existing = self._claim_idempotency(cur, operation_id, account_id, marketplace_id, idempotency_key, "task", task_id, response)
            if existing:
                return existing
            dependency_values = [UUID(value) for value in (depends_on or [])]
            self._validate_task_dependencies(
                cur, case_id=case_id, task_id=task_id, dependencies=dependency_values,
                operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id,
            )
            cur.execute(f"INSERT INTO {SCHEMA}.tasks(id,case_id,operation_id,account_id,marketplace_id,title,assignee,criterion,priority,depends_on,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (task_id, str(case_id), operation_id, account_id, marketplace_id, title, assignee, criterion, priority, dependency_values, idempotency_key))
            return response

    def update_task(self, context: Any, task_id: UUID | str, *, expected_version: int, status: str | None = None, assignee: str | None = None) -> dict[str, Any]:
        if status is None and assignee is None:
            raise DomainError("no_changes", "Nenhuma alteração fornecida.")
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"UPDATE {SCHEMA}.tasks SET status=COALESCE(%s,status),assignee=COALESCE(%s,assignee),version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,case_id,operation_id,account_id,marketplace_id,title,assignee,criterion,status,priority,depends_on,version,created_at,updated_at", (status, assignee, str(task_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not row:
                raise ConflictError()
            return self._response(row)

    def list_tasks(self, context: Any, *, case_id: UUID | str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,case_id,operation_id,account_id,marketplace_id,title,assignee,criterion,status,priority,depends_on,version,created_at,updated_at FROM {SCHEMA}.tasks WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND (%s::text IS NULL OR case_id=%s) ORDER BY created_at,id", (operation_id, account_id, marketplace_id, str(case_id) if case_id else None, str(case_id) if case_id else None)).fetchall()
            return [self._response(row) for row in rows]

    def _validate_task_dependencies(self, cur: Any, *, case_id: UUID | str, task_id: UUID,
                                    dependencies: list[UUID], operation_id: str,
                                    account_id: str, marketplace_id: str,
                                    additional: Mapping[str, list[UUID]] | None = None) -> None:
        """Reject unknown dependency references and cycles before persistence."""
        rows = cur.execute(
            f"SELECT id,depends_on FROM {SCHEMA}.tasks WHERE case_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s",
            (str(case_id), operation_id, account_id, marketplace_id),
        ).fetchall()
        graph: dict[str, list[str]] = {
            str(row["id"]): [str(value) for value in (row.get("depends_on") or [])]
            for row in rows
        }
        for candidate_id, candidate_dependencies in (additional or {}).items():
            graph[str(candidate_id)] = [str(value) for value in candidate_dependencies]
        graph[str(task_id)] = [str(value) for value in dependencies]
        for node_dependencies in graph.values():
            if any(dependency not in graph for dependency in node_dependencies):
                raise DomainError("dependency_not_found", "Dependência da tarefa não está disponível no contexto.")
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(node: str) -> None:
            if node in visiting:
                raise DomainError("dependency_cycle", "Vínculo de tarefas formaria um ciclo.")
            if node in visited:
                return
            visiting.add(node)
            for dependency in graph[node]:
                visit(dependency)
            visiting.remove(node)
            visited.add(node)

        for node in graph:
            visit(node)

    def ensure_tasks(self, context: Any, *, case_id: UUID | str, tasks: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """Insert stable task IDs in one transaction without overwriting retries."""
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            parent = cur.execute(f"SELECT id FROM {SCHEMA}.cases WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(case_id), operation_id, account_id, marketplace_id)).fetchone()
            if not parent:
                raise DomainError("parent_context_denied", "Caso não pertence ao contexto autorizado.")
            prepared: list[tuple[Any, ...]] = []
            ids: list[UUID] = []
            seen_ids: set[UUID] = set()
            for item in tasks:
                try:
                    task_id = UUID(str(item["id"]))
                except (KeyError, ValueError, TypeError):
                    raise DomainError("task_id_required", "ensure_tasks exige IDs UUID estáveis.") from None
                if task_id in seen_ids:
                    raise DomainError("duplicate_task_id", "ensure_tasks não aceita IDs repetidos no mesmo lote.")
                seen_ids.add(task_id)
                title, assignee, criterion = (str(item.get("title", "")).strip(), str(item.get("assignee", "")).strip(), str(item.get("criterion", "")).strip())
                if not title or not assignee or not criterion:
                    raise DomainError("task_invalid", "Tarefa exige título, responsável e critério.")
                try:
                    dependencies = [UUID(str(value)) for value in item.get("depends_on", ())]
                except (ValueError, TypeError):
                    raise DomainError("invalid_dependency", "Dependência de tarefa deve ser UUID.") from None
                ids.append(task_id)
                prepared.append((task_id, str(case_id), operation_id, account_id, marketplace_id, title, assignee, criterion, int(item.get("priority", 0)), dependencies))
            if not prepared:
                return []
            candidates = {str(item[0]): list(item[9]) for item in prepared}
            self._validate_task_dependencies(
                cur, case_id=case_id, task_id=prepared[0][0], dependencies=list(prepared[0][9]),
                operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id,
                additional=candidates,
            )
            cur.executemany(f"INSERT INTO {SCHEMA}.tasks(id,case_id,operation_id,account_id,marketplace_id,title,assignee,criterion,priority,depends_on) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING", prepared)
            rows = cur.execute(f"SELECT id,case_id,operation_id,account_id,marketplace_id,title,assignee,criterion,status,priority,depends_on,version,created_at,updated_at FROM {SCHEMA}.tasks WHERE id=ANY(%s) AND case_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (ids, str(case_id), operation_id, account_id, marketplace_id)).fetchall()
            by_id = {str(row["id"]): row for row in rows}
            if len(by_id) != len(ids):
                # Deliberately inspect IDs only to distinguish an inaccessible
                # collision from a failed insert without returning its data.
                collision = cur.execute(f"SELECT id FROM {SCHEMA}.tasks WHERE id=ANY(%s)", (ids,)).fetchall()
                if collision:
                    raise DomainError("task_context_conflict", "ID de tarefa pertence a outro contexto.")
                raise ConflictError("Não foi possível confirmar o lote de tarefas.")
            return [self._response(by_id[str(task_id)]) for task_id in ids]

    def create_evidence(self, context: Any, *, source_type: str, source_ref: str, checksum: str, classification: str, observed_at: datetime, collected_at: datetime, metadata: Mapping[str, Any] | None = None, idempotency_key: str | None = None, evidence_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        evidence_id = evidence_id or uuid4()
        with self._scoped(context) as cur:
            duplicate = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,status,observed_at,collected_at,metadata,version FROM {SCHEMA}.evidences WHERE checksum=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (checksum, operation_id, account_id, marketplace_id)).fetchone()
            if duplicate:
                return self._response(duplicate)
            response = {"id": str(evidence_id), "operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id, "source_type": source_type, "source_ref": source_ref, "checksum": checksum, "classification": classification, "status": "active", "observed_at": observed_at.isoformat(), "collected_at": collected_at.isoformat(), "metadata": _json(metadata or {}), "version": 1}
            existing = self._claim_idempotency(cur, operation_id, account_id, marketplace_id, idempotency_key, "evidence", evidence_id, response)
            if existing:
                return existing
            cur.execute(f"INSERT INTO {SCHEMA}.evidences(id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,observed_at,collected_at,metadata,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (evidence_id, operation_id, account_id, marketplace_id, source_type, source_ref, checksum, classification, observed_at, collected_at, Jsonb(metadata or {}), idempotency_key))
            return response

    def list_evidences(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,status,observed_at,collected_at,metadata,version FROM {SCHEMA}.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY collected_at,id", (operation_id, account_id, marketplace_id)).fetchall()
            return [self._response(row) for row in rows]

    def persist_external_snapshot(self, context: Any, *, provider: str, snapshot_ref: str,
                                  checksum: str, payload: Mapping[str, Any], row_count: int,
                                  status: str, observed_at: datetime,
                                  evidence_id: UUID | str | None = None) -> dict[str, Any]:
        """Persist a bounded provider snapshot idempotently inside the scope."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(provider, str) or not provider.strip() or not isinstance(snapshot_ref, str) or not snapshot_ref.strip():
            raise DomainError("snapshot_identity_invalid", "Snapshot exige provider e referência.")
        if not isinstance(checksum, str) or len(checksum) < 16 or not isinstance(row_count, int) or isinstance(row_count, bool) or row_count < 0:
            raise DomainError("snapshot_metadata_invalid", "Metadados de snapshot inválidos.")
        if status not in {"observed", "partial", "waiting_data", "failed"}:
            raise DomainError("snapshot_status_invalid", "Status de snapshot inválido.")
        if not isinstance(observed_at, datetime):
            raise DomainError("snapshot_observed_at_invalid", "Data do snapshot inválida.")
        snapshot_id = uuid4()
        columns = "id,operation_id,account_id,marketplace_id,provider,snapshot_ref,checksum,payload,row_count,status,evidence_id,observed_at,created_at"
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.external_snapshots
                (id,operation_id,account_id,marketplace_id,provider,snapshot_ref,checksum,payload,row_count,status,evidence_id,observed_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (operation_id,account_id,marketplace_id,provider,snapshot_ref) DO UPDATE
                SET checksum=EXCLUDED.checksum,payload=EXCLUDED.payload,row_count=EXCLUDED.row_count,
                    status=EXCLUDED.status,evidence_id=EXCLUDED.evidence_id,observed_at=EXCLUDED.observed_at
                RETURNING {columns}""",
                (snapshot_id, operation_id, account_id, marketplace_id, provider.strip(), snapshot_ref.strip(),
                 checksum, Jsonb(_json(payload)), row_count, status, UUID(str(evidence_id)) if evidence_id else None, observed_at),
            ).fetchone()
            assert row is not None
            return self._response(row)

    def list_external_snapshots(self, context: Any, *, provider: str | None = None,
                                limit: int = 50) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise DomainError("snapshot_limit_invalid", "Limite de snapshots inválido.")
        predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s"]
        params: list[Any] = [operation_id, account_id, marketplace_id]
        if provider is not None:
            predicates.append("provider=%s")
            params.append(provider)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,provider,snapshot_ref,checksum,payload,row_count,status,evidence_id,observed_at,created_at FROM {SCHEMA}.external_snapshots WHERE {' AND '.join(predicates)} ORDER BY observed_at DESC,id DESC LIMIT %s",
                (*params, limit),
            ).fetchall()
            return [self._response(row) for row in rows]

    def list_evidences_page(self, context: Any, *, source_type: str, limit: int = 50,
                            cursor: int = 0) -> dict[str, Any]:
        """Read one bounded, contextual evidence page without loading the collection."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(source_type, str) or not source_type.strip():
            raise DomainError("evidence_source_invalid", "Tipo de evidência inválido.")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError("invalid_limit", "O limite deve estar entre 1 e 100.")
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError("cursor_invalid", "Cursor inválido.")
        scope = (operation_id, account_id, marketplace_id, source_type.strip())
        where = "operation_id=%s AND account_id=%s AND marketplace_id=%s AND source_type=%s"
        columns = "id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,status,observed_at,collected_at,metadata,version"
        with self._scoped(context) as cur:
            total = cur.execute(f"SELECT count(*) AS total FROM {SCHEMA}.evidences WHERE {where}", scope).fetchone()["total"]
            partial = cur.execute(
                f"SELECT EXISTS(SELECT 1 FROM {SCHEMA}.evidences WHERE {where} AND jsonb_typeof(COALESCE(metadata->'warnings','[]'::jsonb))='array' AND jsonb_array_length(COALESCE(metadata->'warnings','[]'::jsonb))>0) AS partial",
                scope).fetchone()["partial"]
            rows = cur.execute(
                f"SELECT {columns} FROM {SCHEMA}.evidences WHERE {where} ORDER BY collected_at DESC,id DESC OFFSET %s LIMIT %s",
                (*scope, cursor, limit)).fetchall()
        next_cursor = cursor + len(rows) if cursor + len(rows) < total else None
        return {"items": [self._response(row) for row in rows], "next_cursor": next_cursor,
                "total": total, "has_partial": bool(partial)}

    def list_evidences_metadata_page(self, context: Any, *, source_types: tuple[str, ...],
                                     metadata_key: str, metadata_value: str,
                                     limit: int = 50, cursor: int = 0,
                                     status: str | None = None) -> dict[str, Any]:
        """Read a bounded evidence timeline filtered by one JSON metadata value."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not source_types or any(not isinstance(value, str) or not value.strip() for value in source_types):
            raise DomainError("evidence_source_invalid", "Tipos de evidência inválidos.")
        if not isinstance(metadata_key, str) or not metadata_key.strip() or not isinstance(metadata_value, str):
            raise DomainError("evidence_filter_invalid", "Filtro de evidência inválido.")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError("invalid_limit", "O limite deve estar entre 1 e 100.")
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError("cursor_invalid", "Cursor inválido.")
        source_values = [value.strip() for value in source_types]
        predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s", "source_type=ANY(%s)", "metadata->>%s=%s"]
        params: list[Any] = [operation_id, account_id, marketplace_id, source_values, metadata_key.strip(), metadata_value]
        if status is not None:
            if not isinstance(status, str) or not status.strip():
                raise DomainError("evidence_status_invalid", "Status de evidência inválido.")
            predicates.append("status=%s")
            params.append(status.strip())
        where = " AND ".join(predicates)
        columns = "id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,status,observed_at,collected_at,metadata,version"
        with self._scoped(context) as cur:
            total = cur.execute(f"SELECT count(*) AS total FROM {SCHEMA}.evidences WHERE {where}", params).fetchone()["total"]
            rows = cur.execute(
                f"SELECT {columns} FROM {SCHEMA}.evidences WHERE {where} ORDER BY collected_at,id OFFSET %s LIMIT %s",
                (*params, cursor, limit)).fetchall()
        next_cursor = cursor + len(rows) if cursor + len(rows) < total else None
        return {"items": [self._response(row) for row in rows], "next_cursor": next_cursor,
                "total": total}

    def list_custom_proposal_evidences_page(self, context: Any, *, proposal_id: str,
                                            limit: int = 50, cursor: int = 0) -> dict[str, Any]:
        """Page proposal and activation evidence without loading unrelated history."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            raise DomainError("proposal_id_required", "Identificador de proposta é obrigatório.")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError("invalid_limit", "O limite deve estar entre 1 e 100.")
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError("cursor_invalid", "Cursor inválido.")
        source_values = ['operator:custom-proposal', 'operator:custom-proposal-revision',
                         'operator:custom-proposal-approval', 'operator:custom-activation-check']
        where = ("operation_id=%s AND account_id=%s AND marketplace_id=%s AND source_type=ANY(%s) "
                 "AND (metadata->'proposal'->>'proposal_id'=%s OR metadata->>'proposal_id'=%s)")
        params = (operation_id, account_id, marketplace_id, source_values, proposal_id.strip(), proposal_id.strip())
        columns = "id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,status,observed_at,collected_at,metadata,version"
        with self._scoped(context) as cur:
            total = cur.execute(f"SELECT count(*) AS total FROM {SCHEMA}.evidences WHERE {where}", params).fetchone()["total"]
            rows = cur.execute(
                f"SELECT {columns} FROM {SCHEMA}.evidences WHERE {where} ORDER BY collected_at,id OFFSET %s LIMIT %s",
                (*params, cursor, limit)).fetchall()
        next_cursor = cursor + len(rows) if cursor + len(rows) < total else None
        return {"items": [self._response(row) for row in rows], "next_cursor": next_cursor,
                "total": total}

    def get_evidence_by_idempotency(self, context: Any, *, source_type: str,
                                    idempotency_key: str) -> dict[str, Any] | None:
        """Resolve one internal command replay without widening list_evidences output."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(source_type, str) or not source_type.strip() or not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise DomainError("evidence_lookup_invalid", "Consulta de evidência inválida.")
        with self._scoped(context) as cur:
            row = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,status,observed_at,collected_at,metadata,idempotency_key,version FROM {SCHEMA}.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND source_type=%s AND idempotency_key=%s",
                (operation_id, account_id, marketplace_id, source_type.strip(), idempotency_key.strip()),
            ).fetchone()
            return self._response(row) if row else None

    def create_proposal(self, context: Any, *, case_id: UUID | str, offer_ref: str, revision: int, payload: Mapping[str, Any], idempotency_key: str | None = None, proposal_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        proposal_id = proposal_id or uuid4()
        response = {"id": str(proposal_id), "case_id": str(case_id), "operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id, "offer_ref": offer_ref, "revision": revision, "payload": _json(payload), "status": "draft"}
        with self._scoped(context) as cur:
            parent = cur.execute(f"SELECT id FROM {SCHEMA}.cases WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(case_id), operation_id, account_id, marketplace_id)).fetchone()
            if not parent:
                raise DomainError("parent_context_denied", "Caso não pertence ao contexto autorizado.")
            existing = self._claim_idempotency(cur, operation_id, account_id, marketplace_id, idempotency_key, "proposal", proposal_id, response)
            if existing:
                return existing
            cur.execute(f"INSERT INTO {SCHEMA}.proposals(id,case_id,operation_id,account_id,marketplace_id,offer_ref,revision,payload,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", (proposal_id, str(case_id), operation_id, account_id, marketplace_id, offer_ref, revision, Jsonb(payload), idempotency_key))
            return response

    def list_proposals(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,case_id,supersedes_id,operation_id,account_id,marketplace_id,offer_ref,revision,payload,status,created_at FROM {SCHEMA}.proposals WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,id", (operation_id, account_id, marketplace_id)).fetchall()
            return [self._response(row) for row in rows]

    def create_proposal_revision(self, context: Any, proposal_id: UUID | str, *, expected_revision: int,
                                 payload: Mapping[str, Any], idempotency_key: str | None = None,
                                 revision_id: UUID | None = None) -> dict[str, Any]:
        """Create an immutable proposal revision linked to its predecessor."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(expected_revision, int) or isinstance(expected_revision, bool) or expected_revision < 1:
            raise DomainError("invalid_revision", "expected_revision deve ser inteiro positivo.")
        if not isinstance(payload, Mapping):
            raise DomainError("proposal_payload_required", "Proposta exige payload estruturado.")
        normalized, payload_hash = _payload_hash(payload)
        revision_id = revision_id or uuid4()
        with self._scoped(context) as cur:
            if idempotency_key:
                prior_key = cur.execute(f"SELECT account_id,marketplace_id,response FROM {SCHEMA}.idempotency_keys WHERE operation_id=%s AND key=%s", (operation_id, idempotency_key)).fetchone()
                if prior_key:
                    if prior_key["account_id"] != account_id or prior_key["marketplace_id"] != marketplace_id:
                        raise DomainError("idempotency_scope_conflict", "Chave de revisão já pertence a outro contexto.")
                    return dict(prior_key["response"])
            predecessor = cur.execute(f"SELECT id,case_id,offer_ref,revision,status FROM {SCHEMA}.proposals WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s FOR UPDATE", (str(proposal_id), operation_id, account_id, marketplace_id)).fetchone()
            if not predecessor:
                raise DomainError("proposal_not_found", "Proposta não encontrada no contexto autorizado.")
            if predecessor["revision"] != expected_revision:
                raise ConflictError("Proposta foi alterada; recarregue a revisão atual.")
            latest = cur.execute(f"SELECT id,revision FROM {SCHEMA}.proposals WHERE case_id=%s AND offer_ref=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY revision DESC LIMIT 1 FOR UPDATE", (str(predecessor["case_id"]), predecessor["offer_ref"], operation_id, account_id, marketplace_id)).fetchone()
            if not latest or latest["id"] != predecessor["id"] or latest["revision"] != expected_revision:
                raise ConflictError("Proposta foi alterada; recarregue a revisão atual.")
            next_revision = expected_revision + 1
            response = {"id": str(revision_id), "case_id": str(predecessor["case_id"]), "supersedes_id": str(predecessor["id"]),
                        "operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id,
                        "offer_ref": predecessor["offer_ref"], "revision": next_revision, "payload": normalized,
                        "payload_hash": payload_hash, "status": "draft"}
            existing = self._claim_idempotency(cur, operation_id, account_id, marketplace_id, idempotency_key, "proposal", revision_id, response)
            if existing:
                return existing
            row = cur.execute(f"INSERT INTO {SCHEMA}.proposals(id,case_id,supersedes_id,operation_id,account_id,marketplace_id,offer_ref,revision,payload,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,case_id,supersedes_id,operation_id,account_id,marketplace_id,offer_ref,revision,payload,status,created_at", (revision_id, str(predecessor["case_id"]), str(predecessor["id"]), operation_id, account_id, marketplace_id, predecessor["offer_ref"], next_revision, Jsonb(normalized), idempotency_key)).fetchone()
            assert row is not None
            result = self._response(row)
            result["payload_hash"] = payload_hash
            return result

    def approve_proposal(self, context: Any, proposal_id: UUID | str, *, revision: int, expected_status: str = "draft", expected_payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            predicates = "id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s AND status=%s"
            params: list[Any] = [str(proposal_id), operation_id, account_id, marketplace_id, revision, expected_status]
            if expected_payload is not None:
                predicates += " AND payload=%s"
                params.append(Jsonb(expected_payload))
            row = cur.execute(f"UPDATE {SCHEMA}.proposals SET status='approved' WHERE {predicates} RETURNING id,case_id,operation_id,account_id,marketplace_id,offer_ref,revision,payload,status,created_at", params).fetchone()
            if not row:
                raise ConflictError("Proposta desatualizada ou fora do contexto.")
            return self._response(row)

    def attach_proposal_evidence(self, context: Any, proposal_id: UUID | str, *, revision: int,
                                 evidence_ids: list[str], actor_id: str) -> dict[str, Any]:
        """Attach only active, same-context evidence to an immutable revision."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise DomainError("invalid_revision", "revision deve ser inteiro positivo.")
        if not isinstance(evidence_ids, list) or not evidence_ids or len(evidence_ids) > 100 or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("evidence_refs_invalid", "Anexo exige evidências e ator válidos.")
        try:
            ids = [UUID(str(value)) for value in evidence_ids]
        except (ValueError, TypeError):
            raise DomainError("evidence_refs_invalid", "Referência de evidência inválida.") from None
        if len(set(ids)) != len(ids):
            raise DomainError("evidence_refs_invalid", "Referências de evidência repetidas.")
        with self._scoped(context) as cur:
            proposal = cur.execute(f"SELECT id,revision FROM {SCHEMA}.proposals WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(proposal_id), operation_id, account_id, marketplace_id)).fetchone()
            if not proposal:
                raise DomainError("proposal_not_found", "Proposta não encontrada no contexto autorizado.")
            if proposal["revision"] != revision:
                raise ConflictError("Revisão da proposta desatualizada.")
            found = cur.execute(f"SELECT id FROM {SCHEMA}.evidences WHERE id=ANY(%s) AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND status='active'", (ids, operation_id, account_id, marketplace_id)).fetchall()
            found_ids = {UUID(str(row["id"])) for row in found}
            if found_ids != set(ids):
                raise DomainError("evidence_scope_denied", "Uma ou mais evidências não pertencem ao contexto ou estão inativas.")
            cur.executemany(f"INSERT INTO {SCHEMA}.proposal_evidence_refs(proposal_id,evidence_id,operation_id,account_id,marketplace_id,revision,attached_by) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", [(str(proposal_id), evidence_id, operation_id, account_id, marketplace_id, revision, actor_id.strip()) for evidence_id in ids])
            rows = cur.execute(f"SELECT evidence_id,revision,attached_by,attached_at FROM {SCHEMA}.proposal_evidence_refs WHERE proposal_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s ORDER BY attached_at,evidence_id", (str(proposal_id), operation_id, account_id, marketplace_id, revision)).fetchall()
            return {"proposal_id": str(proposal_id), "revision": revision, "evidence_ids": [str(row["evidence_id"]) for row in rows], "attached_count": len(rows), "external_mutation": False}

    def list_proposal_evidence(self, context: Any, proposal_id: UUID | str, *, revision: int) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT evidence_id,proposal_id,revision,attached_by,attached_at FROM {SCHEMA}.proposal_evidence_refs WHERE proposal_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s ORDER BY attached_at,evidence_id", (str(proposal_id), operation_id, account_id, marketplace_id, revision)).fetchall()
            return [self._response(row) for row in rows]

    def _record_approval_in_cur(self, cur: Any, *, operation_id: str, account_id: str, marketplace_id: str, proposal_id: UUID | str, revision: int, payload: Mapping[str, Any], actor_id: str, decision: str, reason: str | None, command_key: str, decision_id: UUID) -> dict[str, Any]:
        normalized, payload_hash = _payload_hash(payload)
        existing = cur.execute(
            f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,decision,actor_id,reason,command_key,created_at FROM {SCHEMA}.approval_decisions WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND command_key=%s",
            (operation_id, account_id, marketplace_id, command_key),
        ).fetchone()
        if existing:
            if existing["proposal_id"] != UUID(str(proposal_id)) or existing["revision"] != revision or existing["payload_hash"] != payload_hash or existing["decision"] != decision:
                raise ConflictError("Chave de decisão já foi usada para outro conteúdo.")
            return self._response(existing)

        proposal = cur.execute(
            f"SELECT id,revision,payload,status FROM {SCHEMA}.proposals WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s",
            (str(proposal_id), operation_id, account_id, marketplace_id),
        ).fetchone()
        if not proposal or proposal["revision"] != revision or proposal["payload"] != normalized:
            raise ConflictError("Proposta desatualizada ou fora do contexto.")

        latest = cur.execute(
            f"SELECT decision,payload_hash FROM {SCHEMA}.approval_decisions WHERE proposal_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s ORDER BY created_at DESC,id DESC LIMIT 1",
            (str(proposal_id), operation_id, account_id, marketplace_id, revision),
        ).fetchone()
        if latest:
            if latest["payload_hash"] != payload_hash or latest["decision"] == "revoked" or (decision != "revoked" and latest["decision"] != "revoked"):
                raise ConflictError("Decisão exige nova revisão da proposta.")
            if decision != "revoked" or latest["decision"] != "approved":
                raise ConflictError("A decisão não é aplicável ao estado atual.")
        elif decision == "revoked" or proposal["status"] != "draft":
            raise ConflictError("Proposta não está disponível para decisão.")

        row = cur.execute(
            f"INSERT INTO {SCHEMA}.approval_decisions(id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,decision,actor_id,reason,command_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (operation_id,account_id,marketplace_id,command_key) DO NOTHING RETURNING id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,decision,actor_id,reason,command_key,created_at",
            (decision_id, str(proposal_id), operation_id, account_id, marketplace_id, revision, Jsonb(normalized), payload_hash, decision, actor_id, reason, command_key),
        ).fetchone()
        if not row:
            existing = cur.execute(
                f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,decision,actor_id,reason,command_key,created_at FROM {SCHEMA}.approval_decisions WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND command_key=%s",
                (operation_id, account_id, marketplace_id, command_key),
            ).fetchone()
            if not existing:
                raise ConflictError("Não foi possível confirmar a decisão.")
            if existing["proposal_id"] != UUID(str(proposal_id)) or existing["revision"] != revision or existing["payload_hash"] != payload_hash or existing["decision"] != decision:
                raise ConflictError("Chave de decisão já foi usada para outro conteúdo.")
            return self._response(existing)

        new_status = {"approved": "approved", "rejected": "rejected", "changes_requested": "changes_requested", "revoked": "revoked"}[decision]
        updated = cur.execute(
            f"UPDATE {SCHEMA}.proposals SET status=%s WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s AND payload=%s RETURNING id",
            (new_status, str(proposal_id), operation_id, account_id, marketplace_id, revision, Jsonb(normalized)),
        ).fetchone()
        if not updated:
            raise ConflictError("Proposta foi alterada antes de registrar a decisão.")
        return self._response(row)

    def record_approval(self, context: Any, proposal_id: UUID | str, *, revision: int, payload: Mapping[str, Any], actor_id: str, decision: str, reason: str | None = None, idempotency_key: str | None = None, decision_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise DomainError("invalid_revision", "revision deve ser inteiro positivo.")
        if decision not in {"approved", "rejected", "changes_requested"}:
            raise DomainError("invalid_decision", "Decisão de aprovação inválida.")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("actor_required", "A decisão precisa identificar o aprovador.")
        normalized, payload_hash = _payload_hash(payload)
        command_key = idempotency_key or hashlib.sha256(f"{proposal_id}:{revision}:{decision}:{payload_hash}:{actor_id}".encode("utf-8")).hexdigest()
        with self._scoped(context) as cur:
            return self._record_approval_in_cur(cur, operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id, proposal_id=proposal_id, revision=revision, payload=normalized, actor_id=actor_id.strip(), decision=decision, reason=reason, command_key=command_key, decision_id=decision_id or uuid4())

    def revoke_approval(self, context: Any, proposal_id: UUID | str, *, revision: int, actor_id: str, reason: str, idempotency_key: str | None = None, decision_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("actor_required", "A revogação precisa identificar o gestor.")
        if not isinstance(reason, str) or not reason.strip():
            raise DomainError("reason_required", "A revogação precisa informar o motivo.")
        with self._scoped(context) as cur:
            proposal = cur.execute(
                f"SELECT revision,payload,status FROM {SCHEMA}.proposals WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s",
                (str(proposal_id), operation_id, account_id, marketplace_id),
            ).fetchone()
            if not proposal or proposal["revision"] != revision or proposal["status"] != "approved":
                raise ConflictError("Aprovação não está disponível para revogação.")
            normalized, payload_hash = _payload_hash(proposal["payload"])
            command_key = idempotency_key or hashlib.sha256(f"revoke:{proposal_id}:{revision}:{payload_hash}:{actor_id}".encode("utf-8")).hexdigest()
            return self._record_approval_in_cur(cur, operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id, proposal_id=proposal_id, revision=revision, payload=normalized, actor_id=actor_id.strip(), decision="revoked", reason=reason.strip(), command_key=command_key, decision_id=decision_id or uuid4())

    def list_approvals(self, context: Any, *, proposal_id: UUID | str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            params: list[Any] = [operation_id, account_id, marketplace_id]
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s"
            if proposal_id is not None:
                where += " AND proposal_id=%s"
                params.append(str(proposal_id))
            rows = cur.execute(f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,decision,actor_id,reason,command_key,created_at FROM {SCHEMA}.approval_decisions WHERE {where} ORDER BY created_at,id", params).fetchall()
            return [self._response(row) for row in rows]

    def prepare_publication_attempt(self, context: Any, *, proposal_id: UUID | str, revision: int,
                                    payload: Mapping[str, Any], idempotency_key: str,
                                    actor_id: str, attempt_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1 or not isinstance(idempotency_key, str) or not idempotency_key.strip() or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("publication_attempt_invalid", "Tentativa exige revisão, chave e ator.")
        normalized, payload_hash = _payload_hash(payload)
        attempt_id = attempt_id or uuid4()
        columns = "id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,status,idempotency_key,send_idempotency_key,external_reference,verification,version,created_by,created_at,updated_at"
        with self._scoped(context) as cur:
            self._assert_pause_open(cur, operation_id, account_id, marketplace_id)
            prior = cur.execute(f"SELECT {columns} FROM {SCHEMA}.publication_attempts WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
            if prior:
                if prior["account_id"] != account_id or prior["marketplace_id"] != marketplace_id or prior["proposal_id"] != UUID(str(proposal_id)) or prior["revision"] != revision or prior["payload_hash"] != payload_hash:
                    raise DomainError("idempotency_scope_conflict", "Chave de publicação já foi usada para outro conteúdo.")
                return self._response(prior)
            proposal = cur.execute(f"SELECT id,revision,payload,status FROM {SCHEMA}.proposals WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(proposal_id), operation_id, account_id, marketplace_id)).fetchone()
            if not proposal:
                raise DomainError("proposal_not_found", "Proposta não encontrada no contexto autorizado.")
            if proposal["revision"] != revision or proposal["payload"] != normalized or proposal["status"] != "approved":
                raise ConflictError("Publicação exige a proposta aprovada e o payload exato.")
            approval = cur.execute(f"SELECT decision,payload_hash FROM {SCHEMA}.approval_decisions WHERE proposal_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s ORDER BY created_at DESC,id DESC LIMIT 1", (str(proposal_id), operation_id, account_id, marketplace_id, revision)).fetchone()
            if not approval or approval["decision"] != "approved" or approval["payload_hash"] != payload_hash:
                raise ConflictError("Aprovação aplicável não encontrada para publicação.")
            row = cur.execute(f"INSERT INTO {SCHEMA}.publication_attempts(id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,status,idempotency_key,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'prepared',%s,%s) RETURNING {columns}", (attempt_id, str(proposal_id), operation_id, account_id, marketplace_id, revision, Jsonb(normalized), payload_hash, idempotency_key, actor_id.strip())).fetchone()
            assert row is not None
            return self._response(row)

    def get_publication_attempt(self, context: Any, attempt_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        columns = "id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,status,idempotency_key,send_idempotency_key,external_reference,verification,version,created_by,created_at,updated_at"
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT {columns} FROM {SCHEMA}.publication_attempts WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(attempt_id), operation_id, account_id, marketplace_id)).fetchone()
            return self._response(row) if row else None

    def list_publication_attempts(self, context: Any, *, proposal_id: UUID | str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        columns = "id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,status,idempotency_key,send_idempotency_key,external_reference,verification,version,created_by,created_at,updated_at"
        predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s"]
        params: list[Any] = [operation_id, account_id, marketplace_id]
        if proposal_id is not None:
            predicates.append("proposal_id=%s")
            params.append(str(proposal_id))
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT {columns} FROM {SCHEMA}.publication_attempts WHERE {' AND '.join(predicates)} ORDER BY created_at,id", params).fetchall()
            return [self._response(row) for row in rows]

    def send_publication_attempt(self, context: Any, attempt_id: UUID | str, *, expected_version: int,
                                 idempotency_key: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(expected_version, int) or expected_version < 1 or not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise DomainError("publication_send_invalid", "Envio assistido exige versão e chave.")
        columns = "id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,status,idempotency_key,send_idempotency_key,external_reference,verification,version,created_by,created_at,updated_at"
        with self._scoped(context) as cur:
            self._assert_pause_open(cur, operation_id, account_id, marketplace_id)
            prior = cur.execute(f"SELECT {columns} FROM {SCHEMA}.publication_attempts WHERE operation_id=%s AND send_idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
            if prior:
                if prior["account_id"] != account_id or prior["marketplace_id"] != marketplace_id or prior["id"] != UUID(str(attempt_id)):
                    raise DomainError("idempotency_scope_conflict", "Chave de envio já pertence a outra tentativa.")
                return self._response(prior)
            current = cur.execute(f"SELECT status,version FROM {SCHEMA}.publication_attempts WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(attempt_id), operation_id, account_id, marketplace_id)).fetchone()
            if not current:
                raise DomainError("publication_attempt_not_found", "Tentativa de publicação não encontrada.")
            if current["status"] != "prepared":
                raise ConflictError("Tentativa não está preparada para envio.")
            if current["version"] != expected_version:
                raise ConflictError()
            row = cur.execute(f"UPDATE {SCHEMA}.publication_attempts SET status='sent_assisted',send_idempotency_key=%s,version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND status='prepared' AND version=%s RETURNING {columns}", (idempotency_key, str(attempt_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not row:
                raise ConflictError()
            return self._response(row)

    def reconcile_publication_attempt(self, context: Any, attempt_id: UUID | str, *, expected_version: int,
                                      outcome: str, external_reference: str | None = None,
                                      verification: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        status_map = {"confirmed": "confirmed", "partial": "partial", "unknown": "unknown", "failed": "failed"}
        if outcome not in status_map:
            raise DomainError("invalid_publication_reconciliation", "Resultado de publicação inválido.")
        columns = "id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,status,idempotency_key,send_idempotency_key,external_reference,verification,version,created_by,created_at,updated_at"
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT {columns} FROM {SCHEMA}.publication_attempts WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s FOR UPDATE", (str(attempt_id), operation_id, account_id, marketplace_id)).fetchone()
            if not row:
                raise DomainError("publication_attempt_not_found", "Tentativa de publicação não encontrada.")
            if row["version"] != expected_version:
                raise ConflictError()
            if row["status"] not in {"sent_assisted", "unknown", "partial"}:
                raise ConflictError("Reconciliação exige tentativa enviada ou em estado incerto.")
            target = status_map[outcome]
            updated = cur.execute(f"UPDATE {SCHEMA}.publication_attempts SET status=%s,external_reference=%s,verification=%s,version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING {columns}", (target, external_reference, Jsonb(verification or {}), str(attempt_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not updated:
                raise ConflictError()
            return self._response(updated)

    @staticmethod
    def _pause_select(cur: Any, operation_id: str, account_id: str, marketplace_id: str) -> Any:
        cur.execute(f"INSERT INTO {SCHEMA}.pause_barriers(operation_id,account_id,marketplace_id,status) VALUES (%s,%s,%s,'running') ON CONFLICT (operation_id,account_id,marketplace_id) DO NOTHING", (operation_id, account_id, marketplace_id))
        return cur.execute(f"SELECT operation_id,account_id,marketplace_id,status,generation,version,requested_by,reason,requested_at,paused_at,resumed_at FROM {SCHEMA}.pause_barriers WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s FOR UPDATE", (operation_id, account_id, marketplace_id)).fetchone()

    @classmethod
    def _assert_pause_open(cls, cur: Any, operation_id: str, account_id: str, marketplace_id: str) -> int:
        barrier = cls._pause_select(cur, operation_id, account_id, marketplace_id)
        if barrier and barrier["status"] in {"requested", "paused"}:
            raise DomainError("pause_barrier_active", "Despacho retido pela barreira de pausa persistida.")
        return int(barrier["generation"] if barrier else 0)

    def get_pause(self, context: Any) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = self._pause_select(cur, operation_id, account_id, marketplace_id)
            assert row is not None
            return self._response(row)

    def request_pause(self, context: Any, *, actor_id: str, reason: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not actor_id.strip() or not reason.strip():
            raise DomainError("pause_request_invalid", "Pausa precisa identificar ator e motivo.")
        with self._scoped(context) as cur:
            row = self._pause_select(cur, operation_id, account_id, marketplace_id)
            assert row is not None
            if row["status"] == "running":
                row = cur.execute(f"UPDATE {SCHEMA}.pause_barriers SET status='requested',requested_by=%s,reason=%s,requested_at=now(),version=version+1 WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s RETURNING operation_id,account_id,marketplace_id,status,generation,version,requested_by,reason,requested_at,paused_at,resumed_at", (actor_id.strip(), reason.strip(), operation_id, account_id, marketplace_id)).fetchone()
            return self._response(row)

    def confirm_pause(self, context: Any, *, expected_version: int, actor_id: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = self._pause_select(cur, operation_id, account_id, marketplace_id)
            assert row is not None
            if row["status"] == "paused":
                return self._response(row)
            if row["status"] != "requested":
                raise ConflictError("Pausa precisa ser solicitada antes da confirmação.")
            updated = cur.execute(f"UPDATE {SCHEMA}.pause_barriers SET status='paused',generation=generation+1,version=version+1,paused_at=now() WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING operation_id,account_id,marketplace_id,status,generation,version,requested_by,reason,requested_at,paused_at,resumed_at", (operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not updated:
                raise ConflictError("Barreira de pausa foi alterada; recarregue o estado.")
            return self._response(updated)

    def resume_pause(self, context: Any, *, expected_version: int, actor_id: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = self._pause_select(cur, operation_id, account_id, marketplace_id)
            assert row is not None
            if row["status"] == "running":
                return self._response(row)
            if row["status"] != "paused":
                raise ConflictError("Pausa precisa ser confirmada antes da retomada.")
            updated = cur.execute(f"UPDATE {SCHEMA}.pause_barriers SET status='running',generation=generation+1,version=version+1,resumed_at=now() WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING operation_id,account_id,marketplace_id,status,generation,version,requested_by,reason,requested_at,paused_at,resumed_at", (operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not updated:
                raise ConflictError("Barreira de pausa foi alterada; recarregue o estado.")
            return self._response(updated)

    def prepare_execution(self, context: Any, *, proposal_id: UUID | str, revision: int, payload: Mapping[str, Any], idempotency_key: str, mode: str = "assisted", autonomy_rule_id: UUID | str | None = None, execution_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not idempotency_key or len(idempotency_key) > 200:
            raise DomainError("idempotency_key_required", "Execução precisa de chave idempotente.")
        if mode not in {"assisted", "simulated", "autonomous"}:
            raise DomainError("invalid_execution_mode", "Modo de execução inválido.")
        if mode == "autonomous" and not autonomy_rule_id:
            raise DomainError("autonomy_rule_required", "Execução autônoma exige regra ativa associada.")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise DomainError("invalid_revision", "revision deve ser inteiro positivo.")
        normalized, payload_hash = _payload_hash(payload)
        execution_id = execution_id or uuid4()
        with self._scoped(context) as cur:
            pause_generation = self._assert_pause_open(cur, operation_id, account_id, marketplace_id)
            existing = cur.execute(f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,autonomy_rule_id,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at FROM {SCHEMA}.executions WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
            if existing:
                if existing["account_id"] != account_id or existing["marketplace_id"] != marketplace_id or existing["proposal_id"] != UUID(str(proposal_id)) or existing["revision"] != revision or existing["payload_hash"] != payload_hash:
                    raise DomainError("idempotency_scope_conflict", "Chave de execução já foi usada em outro contexto ou conteúdo.")
                return self._response(existing)
            proposal = cur.execute(f"SELECT id,revision,payload,status FROM {SCHEMA}.proposals WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(proposal_id), operation_id, account_id, marketplace_id)).fetchone()
            if not proposal or proposal["revision"] != revision or proposal["payload"] != normalized or proposal["status"] != "approved":
                raise ConflictError("Execução exige proposta aprovada com payload exato.")
            approval = cur.execute(f"SELECT decision,payload_hash FROM {SCHEMA}.approval_decisions WHERE proposal_id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s ORDER BY created_at DESC,id DESC LIMIT 1", (str(proposal_id), operation_id, account_id, marketplace_id, revision)).fetchone()
            if not approval or approval["decision"] != "approved" or approval["payload_hash"] != payload_hash:
                raise ConflictError("Execução exige aprovação vigente para a revisão.")
            rule_uuid = UUID(str(autonomy_rule_id)) if autonomy_rule_id else None
            row = cur.execute(f"INSERT INTO {SCHEMA}.executions(id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,autonomy_rule_id,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'prepared',%s,%s,%s) RETURNING id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,autonomy_rule_id,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at", (execution_id, str(proposal_id), operation_id, account_id, marketplace_id, revision, Jsonb(normalized), payload_hash, pause_generation, mode, rule_uuid, idempotency_key)).fetchone()
            assert row is not None
            return self._response(row)

    def get_execution(self, context: Any, execution_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at FROM {SCHEMA}.executions WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(execution_id), operation_id, account_id, marketplace_id)).fetchone()
            return self._response(row) if row else None

    def list_executions(self, context: Any, *, proposal_id: UUID | str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            params: list[Any] = [operation_id, account_id, marketplace_id]
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s"
            if proposal_id is not None:
                where += " AND proposal_id=%s"
                params.append(str(proposal_id))
            rows = cur.execute(f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at FROM {SCHEMA}.executions WHERE {where} ORDER BY created_at,id", params).fetchall()
            return [self._response(row) for row in rows]

    def list_in_flight_executions(self, context: Any, *, proposal_id: UUID | str | None = None) -> list[dict[str, Any]]:
        """Return sent actions whose provider outcome still needs readback.

        This is deliberately derived from persisted execution state so a
        restarted worker/dashboard cannot lose an action that may already have
        reached Amazon.  Unknown/partial states remain visible until an
        explicit reconciliation closes them; no retry is implied by this read.
        """
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            params: list[Any] = [operation_id, account_id, marketplace_id]
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s AND status IN ('sent_assisted','unknown','partial')"
            if proposal_id is not None:
                where += " AND proposal_id=%s"
                params.append(str(proposal_id))
            rows = cur.execute(f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at FROM {SCHEMA}.executions WHERE {where} ORDER BY sent_at NULLS LAST,created_at,id", params).fetchall()
            return [self._response(row) for row in rows]

    def send_execution(self, context: Any, execution_id: UUID | str, *, expected_version: int, idempotency_key: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not idempotency_key or len(idempotency_key) > 200:
            raise DomainError("idempotency_key_required", "Envio assistido precisa de chave idempotente.")
        with self._scoped(context) as cur:
            current_generation = self._assert_pause_open(cur, operation_id, account_id, marketplace_id)
            row = cur.execute(f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at FROM {SCHEMA}.executions WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(execution_id), operation_id, account_id, marketplace_id)).fetchone()
            if not row:
                raise ConflictError("Execução não encontrada no contexto atual.")
            if row["status"] != "prepared":
                if row["idempotency_key"] == idempotency_key:
                    return self._response(row)
                raise ConflictError("Execução já foi enviada ou reconciliada.")
            if int(row["pause_generation"]) != current_generation:
                raise DomainError("fencing_stale", "Execução foi preparada antes da barreira; revalide e prepare novamente.")
            conflict = cur.execute(f"SELECT id,account_id,marketplace_id FROM {SCHEMA}.executions WHERE operation_id=%s AND idempotency_key=%s AND id<>%s", (operation_id, idempotency_key, str(execution_id))).fetchone()
            if conflict:
                raise DomainError("idempotency_scope_conflict", "Chave de envio já foi usada por outra execução.")
            updated = cur.execute(f"UPDATE {SCHEMA}.executions SET status='sent_assisted',sent_at=now(),idempotency_key=%s,version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND status='prepared' AND version=%s RETURNING id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at", (idempotency_key, str(execution_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not updated:
                raise ConflictError("Execução foi alterada antes do envio.")
            return self._response(updated)

    def reconcile_execution(self, context: Any, execution_id: UUID | str, *, expected_version: int, outcome: str, external_reference: str | None = None, verification: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if outcome not in {"confirmed", "partial", "unknown", "failed"}:
            raise DomainError("invalid_reconciliation", "Resultado de reconciliação inválido.")
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at FROM {SCHEMA}.executions WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(execution_id), operation_id, account_id, marketplace_id)).fetchone()
            if not row:
                raise ConflictError("Execução não encontrada no contexto atual.")
            if row["status"] == outcome:
                return self._response(row)
            if row["status"] not in {"sent_assisted", "unknown", "partial"}:
                raise ConflictError("Execução ainda não está disponível para reconciliação.")
            updated = cur.execute(f"UPDATE {SCHEMA}.executions SET status=%s,confirmed_at=CASE WHEN %s='confirmed' THEN now() ELSE NULL END,external_reference=%s,verification=%s,version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,proposal_id,operation_id,account_id,marketplace_id,revision,payload,payload_hash,pause_generation,status,mode,idempotency_key,sent_at,confirmed_at,external_reference,verification,version,created_at,updated_at", (outcome, outcome, external_reference, Jsonb(verification or {}), str(execution_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not updated:
                raise ConflictError("Execução foi alterada antes da reconciliação.")
            return self._response(updated)

    def append_audit(self, context: Any, *, actor_id: str, actor_type: str, action: str, object_type: str, object_id: str, result: str, correlation_id: str | None = None, metadata: Mapping[str, Any] | None = None, event_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        event_id = event_id or uuid4()
        clean_metadata = Redactor.value(dict(metadata or {}))
        response = {"id": str(event_id), "operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id, "actor_id": actor_id, "actor_type": actor_type, "action": action, "object_type": object_type, "object_id": object_id, "result": result, "correlation_id": correlation_id, "metadata": _json(clean_metadata)}
        with self._scoped(context) as cur:
            cur.execute(f"INSERT INTO {SCHEMA}.audit_events(id,operation_id,account_id,marketplace_id,actor_id,actor_type,action,object_type,object_id,result,correlation_id,metadata) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (event_id, operation_id, account_id, marketplace_id, actor_id, actor_type, action, object_type, object_id, result, correlation_id, Jsonb(clean_metadata)))
            return response

    def create_export(self, context: Any, *, kind: str, payload: Mapping[str, Any], actor_id: str, ttl_seconds: int = 900, idempotency_key: str | None = None, export_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if kind not in {"executions", "audit", "reports"}:
            raise DomainError("invalid_export_kind", "Tipo de exportação inválido.")
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 30 <= ttl_seconds <= 3600:
            raise DomainError("invalid_export_ttl", "A validade deve estar entre 30 e 3600 segundos.")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("actor_required", "Exportação precisa identificar o solicitante.")
        normalized = _json(payload)
        encoded = json.dumps(normalized, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
        checksum = hashlib.sha256(encoded).hexdigest()
        export_id = export_id or uuid4()
        with self._scoped(context) as cur:
            if idempotency_key:
                existing = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,kind,payload,checksum,idempotency_key,created_by,expires_at,created_at FROM {SCHEMA}.export_jobs WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
                if existing:
                    if existing["account_id"] != account_id or existing["marketplace_id"] != marketplace_id or existing["kind"] != kind or existing["checksum"] != checksum:
                        raise DomainError("idempotency_scope_conflict", "Chave de exportação já foi usada para outro conteúdo.")
                    return self._response(existing)
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
            row = cur.execute(f"INSERT INTO {SCHEMA}.export_jobs(id,operation_id,account_id,marketplace_id,kind,payload,checksum,idempotency_key,created_by,expires_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,operation_id,account_id,marketplace_id,kind,payload,checksum,idempotency_key,created_by,expires_at,created_at", (export_id, operation_id, account_id, marketplace_id, kind, Jsonb(normalized), checksum, idempotency_key, actor_id.strip(), expires_at)).fetchone()
            assert row is not None
            return self._response(row)

    def get_export(self, context: Any, export_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,kind,payload,checksum,idempotency_key,created_by,expires_at,created_at,expires_at <= now() AS expired FROM {SCHEMA}.export_jobs WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(export_id), operation_id, account_id, marketplace_id)).fetchone()
            if not row:
                return None
            if row["expired"]:
                raise DomainError("export_expired", "A exportação expirou; gere um novo snapshot autorizado.")
            row.pop("expired", None)
            return self._response(row)

    def list_exports(self, context: Any, *, kind: str | None = None,
                     limit: int = 50, cursor: int = 0) -> dict[str, Any]:
        """List export metadata in one context without returning payloads."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError("invalid_limit", "O limite deve estar entre 1 e 100.")
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError("cursor_invalid", "Cursor inválido.")
        if kind is not None and (not isinstance(kind, str) or not kind.strip() or len(kind) > 100):
            raise DomainError("export_kind_invalid", "Tipo de exportação inválido.")
        predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s"]
        params: list[Any] = [operation_id, account_id, marketplace_id]
        if kind is not None:
            predicates.append("kind=%s")
            params.append(kind)
        with self._scoped(context) as cur:
            total = cur.execute(
                f"SELECT count(*) AS total FROM {SCHEMA}.export_jobs WHERE {' AND '.join(predicates)}",
                params).fetchone()["total"]
            rows = cur.execute(
                f"SELECT id,kind,checksum,created_by,created_at,expires_at,expires_at <= now() AS expired "
                f"FROM {SCHEMA}.export_jobs WHERE {' AND '.join(predicates)} "
                "ORDER BY created_at DESC,id DESC OFFSET %s LIMIT %s",
                (*params, cursor, limit)).fetchall()
            next_cursor = cursor + len(rows) if cursor + len(rows) < total else None
            return {"items": [self._response(row) for row in rows], "next_cursor": next_cursor,
                    "total": total, "coverage": "complete"}

    def list_audit(self, context: Any, *, correlation_id: str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,actor_id,actor_type,action,object_type,object_id,result,correlation_id,metadata,occurred_at FROM {SCHEMA}.audit_events WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND (%s::text IS NULL OR correlation_id=%s) ORDER BY occurred_at,id", (operation_id, account_id, marketplace_id, correlation_id, correlation_id)).fetchall()
            return [self._response(row) for row in rows]

    def get_audit_event(self, context: Any, event_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,actor_id,actor_type,action,object_type,object_id,result,correlation_id,metadata,occurred_at FROM {SCHEMA}.audit_events WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(event_id), operation_id, account_id, marketplace_id)).fetchone()
            return self._response(row) if row else None

    def list_audit_page(self, context: Any, *, limit: int = 50, cursor: str | None = None, result: str | None = None, object_type: str | None = None, object_id: str | None = None, correlation_id: str | None = None) -> dict[str, Any]:
        """Return a stable, context-bound audit page with an opaque cursor."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise DomainError("invalid_limit", "O limite deve estar entre 1 e 100.")
        filter_key = json.dumps({"result": result, "object_type": object_type, "object_id": object_id, "correlation_id": correlation_id}, sort_keys=True, separators=(",", ":"))
        filter_hash = hashlib.sha256(filter_key.encode("utf-8")).hexdigest()
        cursor_values: tuple[datetime, str] | None = None
        if cursor:
            try:
                decoded = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii") + b"=" * (-len(cursor) % 4)).decode("utf-8"))
                if decoded.get("scope") != [operation_id, account_id, marketplace_id] or decoded.get("filter") != filter_hash:
                    raise ValueError
                occurred_at = datetime.fromisoformat(str(decoded["occurred_at"]))
                event_id = str(UUID(str(decoded["id"])))
                cursor_values = (occurred_at, event_id)
            except (ValueError, KeyError, TypeError, UnicodeError, json.JSONDecodeError, base64.binascii.Error):
                raise DomainError("cursor_invalid", "Cursor expirado ou incompatível; recarregue o histórico.") from None
        with self._scoped(context) as cur:
            predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s"]
            params: list[Any] = [operation_id, account_id, marketplace_id]
            if result is not None:
                predicates.append("result=%s")
                params.append(result)
            if object_type is not None:
                predicates.append("object_type=%s")
                params.append(object_type)
            if object_id is not None:
                predicates.append("object_id=%s")
                params.append(object_id)
            if correlation_id is not None:
                predicates.append("correlation_id=%s")
                params.append(correlation_id)
            if cursor_values is not None:
                predicates.append("(occurred_at,id) < (%s,%s)")
                params.extend(cursor_values)
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,actor_id,actor_type,action,object_type,object_id,result,correlation_id,metadata,occurred_at FROM {SCHEMA}.audit_events WHERE {' AND '.join(predicates)} ORDER BY occurred_at DESC,id DESC LIMIT %s", (*params, limit + 1)).fetchall()
            has_next = len(rows) > limit
            rows = rows[:limit]
            next_cursor = None
            if has_next and rows:
                last = rows[-1]
                payload = {"scope": [operation_id, account_id, marketplace_id], "filter": filter_hash, "occurred_at": last["occurred_at"].isoformat(), "id": str(last["id"])}
                next_cursor = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")
            return {"items": [self._response(row) for row in rows], "next_cursor": next_cursor, "coverage": "complete"}

    def create_notification(self, context: Any, *, event: Mapping[str, Any], recipient_id: str,
                            idempotency_key: str | None = None, notification_id: UUID | None = None) -> dict[str, Any]:
        """Persist an internal notification after rechecking its context.

        This method only creates an in-app record. It never sends an external
        message. Repeated events and idempotency keys return their first row.
        """
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(event, Mapping) or not isinstance(recipient_id, str) or not recipient_id.strip():
            raise DomainError("notification_invalid", "Evento e destinatário são obrigatórios.")
        from .notifications import NotificationError, create_notification as validate_notification
        supplied = dict(event)
        supplied.update({"operation_id": operation_id, "account_id": account_id,
                         "marketplace_id": marketplace_id, "recipient_ids": [recipient_id]})
        try:
            normalized = validate_notification(supplied, context={"operation_id": operation_id,
                                                                    "account_id": account_id,
                                                                    "marketplace_id": marketplace_id})
        except NotificationError as exc:
            raise DomainError(exc.code, "Evento de notificação inválido.") from None
        notification_id = notification_id or uuid4()
        with self._scoped(context) as cur:
            columns = "id,operation_id,account_id,marketplace_id,recipient_id,event_id,event_type,severity,title,object_ref,occurred_at,read,read_at,delivery_status,delivery_attempts,group_key,evidence_refs,version,idempotency_key,created_at"
            if idempotency_key:
                prior = cur.execute(f"SELECT {columns} FROM {SCHEMA}.notifications WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
                if prior:
                    if prior["account_id"] != account_id or prior["marketplace_id"] != marketplace_id or prior["recipient_id"] != recipient_id:
                        raise DomainError("idempotency_scope_conflict", "Chave de notificação já pertence a outro contexto.")
                    return self._response(prior)
            prior = cur.execute(f"SELECT {columns} FROM {SCHEMA}.notifications WHERE id=%s OR (operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s AND event_id=%s)", (str(notification_id), operation_id, account_id, marketplace_id, recipient_id, normalized["event_id"])).fetchone()
            if prior:
                if prior["operation_id"] != operation_id or prior["account_id"] != account_id or prior["marketplace_id"] != marketplace_id or prior["recipient_id"] != recipient_id:
                    raise DomainError("notification_scope_denied", "Notificação não pertence ao contexto autorizado.")
                return self._response(prior)
            row = cur.execute(f"INSERT INTO {SCHEMA}.notifications(id,operation_id,account_id,marketplace_id,recipient_id,event_id,event_type,severity,title,object_ref,occurred_at,read,read_at,delivery_status,delivery_attempts,group_key,evidence_refs,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING {columns}", (notification_id, operation_id, account_id, marketplace_id, recipient_id, normalized["event_id"], normalized["event_type"], normalized["severity"], normalized["title"], normalized["object_ref"], normalized["occurred_at"], normalized["read"], normalized.get("read_at"), normalized["delivery_status"], normalized["delivery_attempts"], normalized["group_key"], Jsonb(normalized.get("evidence_refs", [])), idempotency_key)).fetchone()
            assert row is not None
            return self._response(row)

    def list_notifications(self, context: Any, *, recipient_id: str, unread_only: bool = False,
                           severity: str | None = None, event_type: str | None = None,
                           delivery_status: str | None = None,
                           cursor: int = 0, limit: int = 50) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(recipient_id, str) or not recipient_id.strip():
            raise DomainError("recipient_required", "Destinatário é obrigatório.")
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError("cursor_invalid", "Cursor inválido.")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError("invalid_limit", "O limite deve estar entre 1 e 100.")
        if severity is not None and severity not in _NOTIFICATION_SEVERITIES:
            raise DomainError("severity_invalid", "Gravidade inválida.")
        predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s", "recipient_id=%s"]
        values: list[Any] = [operation_id, account_id, marketplace_id, recipient_id]
        if unread_only:
            predicates.append("NOT read")
        if severity is not None:
            predicates.append("severity=%s")
            values.append(severity)
        if event_type is not None:
            if not isinstance(event_type, str) or not event_type.strip():
                raise DomainError("event_type_invalid", "Tipo de evento inválido.")
            predicates.append("event_type=%s")
            values.append(event_type)
        if delivery_status is not None:
            if delivery_status not in _NOTIFICATION_DELIVERY_STATUSES:
                raise DomainError("delivery_status_invalid", "Estado de entrega inválido.")
            predicates.append("delivery_status=%s")
            values.append(delivery_status)
        where = " AND ".join(predicates)
        columns = "id,operation_id,account_id,marketplace_id,recipient_id,event_id,event_type,severity,title,object_ref,occurred_at,read,read_at,delivery_status,delivery_attempts,group_key,evidence_refs,version,idempotency_key,created_at"
        with self._scoped(context) as cur:
            total = cur.execute(f"SELECT count(*) AS total FROM {SCHEMA}.notifications WHERE {where}", values).fetchone()["total"]
            rows = cur.execute(f"SELECT {columns} FROM {SCHEMA}.notifications WHERE {where} ORDER BY occurred_at DESC,id DESC OFFSET %s LIMIT %s", [*values, cursor, limit]).fetchall()
            next_cursor = cursor + len(rows) if cursor + len(rows) < total else None
            return {"items": [self._response(row) for row in rows], "next_cursor": next_cursor, "total": total}

    def get_notification(self, context: Any, notification_id: UUID | str, *,
                         recipient_id: str) -> dict[str, Any] | None:
        """Read one notification with an explicit recipient/context boundary."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(recipient_id, str) or not recipient_id.strip():
            raise DomainError("recipient_required", "Destinatário é obrigatório.")
        columns = "id,operation_id,account_id,marketplace_id,recipient_id,event_id,event_type,severity,title,object_ref,occurred_at,read,read_at,delivery_status,delivery_attempts,group_key,evidence_refs,version,idempotency_key,created_at"
        with self._scoped(context) as cur:
            row = cur.execute(
                f"SELECT {columns} FROM {SCHEMA}.notifications WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s",
                (str(notification_id), operation_id, account_id, marketplace_id, recipient_id),
            ).fetchone()
            return self._response(row) if row else None

    def mark_notification_read(self, context: Any, notification_id: UUID | str, *, recipient_id: str,
                               expected_version: int | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        columns = "id,operation_id,account_id,marketplace_id,recipient_id,event_id,event_type,severity,title,object_ref,occurred_at,read,read_at,delivery_status,delivery_attempts,group_key,evidence_refs,version,idempotency_key,created_at"
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT {columns} FROM {SCHEMA}.notifications WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s", (str(notification_id), operation_id, account_id, marketplace_id, recipient_id)).fetchone()
            if not row:
                raise DomainError("notification_not_found", "Notificação não encontrada no contexto autorizado.")
            if expected_version is not None and row["version"] != expected_version:
                raise ConflictError()
            if row["read"]:
                return self._response(row)
            version_clause = " AND version=%s" if expected_version is not None else ""
            params: list[Any] = [str(notification_id), operation_id, account_id, marketplace_id, recipient_id]
            if expected_version is not None:
                params.append(expected_version)
            updated = cur.execute(f"UPDATE {SCHEMA}.notifications SET read=true,read_at=now(),version=version+1 WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s{version_clause} RETURNING {columns}", params).fetchone()
            if not updated:
                raise ConflictError()
            return self._response(updated)

    def reconcile_notification_delivery(self, context: Any, notification_id: UUID | str, *, recipient_id: str,
                                        provider_status: str | None, expected_version: int | None = None) -> dict[str, Any]:
        """Persist a provider outcome after recipient/context and version checks."""
        operation_id, account_id, marketplace_id = _context_values(context)
        from .notifications import NotificationError, reconcile_delivery
        try:
            reconciliation = reconcile_delivery({'notification_id': str(notification_id)},
                                                provider_status=provider_status,
                                                idempotency_supported=True)
        except NotificationError as exc:
            raise DomainError('notification_delivery_invalid', 'Estado de entrega inválido.') from None
        columns = "id,operation_id,account_id,marketplace_id,recipient_id,event_id,event_type,severity,title,object_ref,occurred_at,read,read_at,delivery_status,delivery_attempts,group_key,evidence_refs,version,idempotency_key,created_at"
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT {columns} FROM {SCHEMA}.notifications WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s", (str(notification_id), operation_id, account_id, marketplace_id, recipient_id)).fetchone()
            if not row:
                raise DomainError("notification_not_found", "Notificação não encontrada no contexto autorizado.")
            if expected_version is not None and row["version"] != expected_version:
                raise ConflictError()
            version_clause = " AND version=%s" if expected_version is not None else ""
            params: list[Any] = [reconciliation["status"], str(notification_id), operation_id, account_id, marketplace_id, recipient_id]
            if expected_version is not None:
                params.append(expected_version)
            updated = cur.execute(f"UPDATE {SCHEMA}.notifications SET delivery_status=%s,delivery_attempts=delivery_attempts+1,version=version+1 WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s{version_clause} RETURNING {columns}", params).fetchone()
            if not updated:
                raise ConflictError()
            return {**self._response(updated), 'reconciliation': reconciliation}

    def get_notification_preferences(self, context: Any, *, recipient_id: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(recipient_id, str) or not recipient_id.strip():
            raise DomainError("recipient_required", "Destinatário é obrigatório.")
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT operation_id,account_id,marketplace_id,recipient_id,channels,requested_channels,frequency,quiet_hours,pending_reasons,version,updated_by,updated_at FROM {SCHEMA}.notification_preferences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s", (operation_id, account_id, marketplace_id, recipient_id)).fetchone()
            if row:
                return self._response(row)
            defaults = {"internal": True, "email": False, "sms": False, "webhook": False}
            return {"operation_id": operation_id, "account_id": account_id, "marketplace_id": marketplace_id,
                    "recipient_id": recipient_id, "channels": defaults, "requested_channels": defaults,
                    "frequency": "immediate", "quiet_hours": {}, "pending_reasons": [], "version": 0,
                    "updated_by": None, "updated_at": None}

    def update_notification_preferences(self, context: Any, *, recipient_id: str,
                                        channels: Mapping[str, Any], frequency: str = "immediate",
                                        quiet_hours: Mapping[str, Any] | None = None,
                                        expected_version: int | None = None, actor_id: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(recipient_id, str) or not recipient_id.strip() or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("recipient_required", "Destinatário e ator são obrigatórios.")
        if not isinstance(channels, Mapping) or set(channels) - set(_NOTIFICATION_CHANNELS) or any(not isinstance(value, bool) for value in channels.values()):
            raise DomainError("notification_channels_invalid", "Canais devem ser um mapa booleano conhecido.")
        if frequency not in _NOTIFICATION_FREQUENCIES:
            raise DomainError("notification_frequency_invalid", "Frequência inválida.")
        if quiet_hours is not None and not isinstance(quiet_hours, Mapping):
            raise DomainError("quiet_hours_invalid", "Janela de silêncio inválida.")
        requested = {name: bool(channels.get(name, False)) for name in _NOTIFICATION_CHANNELS}
        effective = dict(requested)
        pending: list[dict[str, str]] = []
        for channel in _NOTIFICATION_CHANNELS[1:]:
            if requested[channel]:
                effective[channel] = False
                pending.append({"channel": channel, "reason": "destination_configuration_and_recipient_authorization"})
        with self._scoped(context) as cur:
            current = cur.execute(f"SELECT version FROM {SCHEMA}.notification_preferences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND recipient_id=%s", (operation_id, account_id, marketplace_id, recipient_id)).fetchone()
            current_version = int(current["version"]) if current else 0
            if expected_version is not None and expected_version != current_version:
                raise ConflictError()
            row = cur.execute(f"INSERT INTO {SCHEMA}.notification_preferences(operation_id,account_id,marketplace_id,recipient_id,channels,requested_channels,frequency,quiet_hours,pending_reasons,version,updated_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (operation_id,account_id,marketplace_id,recipient_id) DO UPDATE SET channels=EXCLUDED.channels,requested_channels=EXCLUDED.requested_channels,frequency=EXCLUDED.frequency,quiet_hours=EXCLUDED.quiet_hours,pending_reasons=EXCLUDED.pending_reasons,version=custom_amazonrobot.notification_preferences.version+1,updated_by=EXCLUDED.updated_by,updated_at=now() RETURNING operation_id,account_id,marketplace_id,recipient_id,channels,requested_channels,frequency,quiet_hours,pending_reasons,version,updated_by,updated_at", (operation_id, account_id, marketplace_id, recipient_id, Jsonb(effective), Jsonb(requested), frequency, Jsonb(dict(quiet_hours or {})), Jsonb(pending), current_version + 1, actor_id)).fetchone()
            assert row is not None
            return self._response(row)

    def record_usage(self, context: Any, *, task_id: str, agent_id: str,
                     units: Any, currency: str, cost: Any = None,
                     cost_status: str = "unknown", period: str,
                     metadata: Mapping[str, Any] | None = None,
                     idempotency_key: str | None = None,
                     event_id: UUID | None = None) -> dict[str, Any]:
        """Record attributable AI/tool usage without conflating Ads spend.

        ``unknown`` cost is intentionally represented as ``NULL`` and exposed
        as unavailable; it is never normalized to zero.  The operation scope
        is checked in SQL in addition to RLS so a privileged database role
        cannot accidentally replay a key into another account.
        """
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(task_id, str) or not task_id.strip() or not isinstance(agent_id, str) or not agent_id.strip():
            raise DomainError("usage_invalid", "Tarefa e agente são obrigatórios.")
        if not isinstance(period, str) or not period.strip() or len(period.strip()) > 100:
            raise DomainError("usage_period_required", "Período de consumo é obrigatório.")
        currency = str(currency).upper().strip()
        if len(currency) != 3 or not currency.isalpha():
            raise DomainError("usage_currency_invalid", "Moeda de consumo inválida.")
        try:
            from .security import SecurityContractError, UsageEvent
            event = UsageEvent(task_id=task_id.strip(), agent_id=agent_id.strip(), units=units,
                               currency=currency, cost=cost, cost_status=cost_status,
                               period=period.strip())
        except SecurityContractError as exc:
            raise DomainError(exc.code, "Consumo de agente inválido.") from None
        if metadata is None:
            metadata = {}
        if not isinstance(metadata, Mapping):
            raise DomainError("usage_metadata_invalid", "Metadados de consumo inválidos.")
        event_id = event_id or uuid4()
        columns = "id,operation_id,account_id,marketplace_id,task_id,agent_id,units,currency,cost,cost_status,period,cost_domain,metadata,idempotency_key,created_at"
        values = (operation_id, account_id, marketplace_id, event.task_id, event.agent_id,
                  event.units, event.currency, event.cost, event.cost_status, event.period,
                  "ai", Jsonb(dict(metadata)), idempotency_key)
        with self._scoped(context) as cur:
            if idempotency_key:
                prior = cur.execute(f"SELECT {columns} FROM {SCHEMA}.usage_events WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
                if prior:
                    if prior["account_id"] != account_id or prior["marketplace_id"] != marketplace_id:
                        raise DomainError("idempotency_scope_conflict", "Chave de consumo já pertence a outro contexto.")
                    same = (prior["task_id"], prior["agent_id"], prior["units"], prior["currency"],
                            prior["cost"], prior["cost_status"], prior["period"], prior["metadata"]) == (
                                event.task_id, event.agent_id, event.units, event.currency, event.cost,
                                event.cost_status, event.period, dict(metadata))
                    if not same:
                        raise DomainError("idempotency_payload_conflict", "Chave de consumo já foi usada com outro payload.")
                    return self._response(prior) | {"cost_available": prior["cost"] is not None, "external_mutation": False}
            row = cur.execute(f"INSERT INTO {SCHEMA}.usage_events(id,operation_id,account_id,marketplace_id,task_id,agent_id,units,currency,cost,cost_status,period,cost_domain,metadata,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING {columns}", (event_id, *values)).fetchone()
            assert row is not None
            return self._response(row) | {"cost_available": row["cost"] is not None, "external_mutation": False}

    def list_usage(self, context: Any, *, task_id: str | None = None,
                   period: str | None = None, limit: int = 100) -> dict[str, Any]:
        """Return scoped usage rows and a fail-closed aggregate."""
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise DomainError("usage_limit_invalid", "O limite de consumo deve estar entre 1 e 500.")
        predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s"]
        params: list[Any] = [operation_id, account_id, marketplace_id]
        if task_id is not None:
            if not isinstance(task_id, str) or not task_id.strip():
                raise DomainError("usage_task_required", "Tarefa inválida.")
            predicates.append("task_id=%s")
            params.append(task_id.strip())
        if period is not None:
            if not isinstance(period, str) or not period.strip():
                raise DomainError("usage_period_required", "Período inválido.")
            predicates.append("period=%s")
            params.append(period.strip())
        where = " AND ".join(predicates)
        columns = "id,operation_id,account_id,marketplace_id,task_id,agent_id,units,currency,cost,cost_status,period,cost_domain,metadata,idempotency_key,created_at"
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT {columns} FROM {SCHEMA}.usage_events WHERE {where} ORDER BY created_at,id LIMIT %s", (*params, limit)).fetchall()
        items = [self._response(row) | {"cost_available": row["cost"] is not None, "external_mutation": False} for row in rows]
        currencies = {str(item["currency"]) for item in items if item.get("cost") is not None}
        known_costs = [Decimal(str(item["cost"])) for item in items if item.get("cost") is not None]
        statuses = {str(item["cost_status"]) for item in items}
        aggregate_currency = next(iter(currencies)) if len(currencies) == 1 else (context.currency if hasattr(context, "currency") else None)
        total_cost = sum(known_costs, Decimal("0")) if known_costs and len(currencies) <= 1 else None
        aggregate_status = "unknown" if "unknown" in statuses else ("estimated" if "estimated" in statuses else ("known" if statuses else "unknown"))
        return {"items": items, "summary": {"units": _json(sum((Decimal(str(item["units"])) for item in items), Decimal("0"))),
                "total_cost": _json(total_cost), "currency": aggregate_currency,
                "cost_status": aggregate_status, "cost_available": total_cost is not None and aggregate_status != "unknown",
                "missing_cost_count": sum(1 for item in items if item.get("cost") is None),
                "cost_domain": "ai", "ads_excluded": True}, "external_mutation": False}

    def save_budget_envelope(self, context: Any, *, envelope_ref: str, period_start: str,
                             period_end: str, currency: str, limit_amount: Any,
                             observed_spend: Any = None, pending_estimate: Any = 0,
                             safety_margin: Any = 0, policy_revision: str,
                             actor_id: str, expected_version: int | None = None,
                             observed_spend_status: str | None = None,
                             observed_spend_at: datetime | None = None,
                             spend_tolerance_seconds: int = 3600,
                             native_limit_verified: bool = False,
                             containment_action: str = "review_policy") -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(envelope_ref, str) or not envelope_ref.strip() or not isinstance(policy_revision, str) or not policy_revision.strip() or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("budget_envelope_invalid", "Envelope, política e ator são obrigatórios.")
        period_start, period_end = _period_values(period_start, period_end)
        currency = str(currency).upper().strip()
        if len(currency) != 3 or not currency.isalpha():
            raise DomainError("currency_invalid", "Moeda inválida.")
        limit_value = _money(limit_amount, "limit_invalid")
        spend_value = _money(observed_spend, "observed_spend_invalid", allow_none=True)
        pending_value = _money(pending_estimate, "pending_estimate_invalid")
        margin_value = _money(safety_margin, "safety_margin_invalid")
        assert limit_value is not None and pending_value is not None and margin_value is not None
        spend_status = observed_spend_status or ("known" if spend_value is not None else "unknown")
        if spend_status not in {"known", "estimated", "unknown"}:
            raise DomainError("observed_spend_status_invalid", "Status de gasto observado inválido.")
        if not isinstance(spend_tolerance_seconds, int) or isinstance(spend_tolerance_seconds, bool) or spend_tolerance_seconds < 0:
            raise DomainError("spend_tolerance_invalid", "Tolerância de gasto inválida.")
        if not isinstance(native_limit_verified, bool) or not isinstance(containment_action, str) or not containment_action.strip():
            raise DomainError("monitoring_policy_invalid", "Política de contenção inválida.")
        spend_at = observed_spend_at or (datetime.now(timezone.utc) if spend_value is not None else None)
        if spend_status != "unknown" and spend_at is None:
            raise DomainError("observed_spend_at_required", "Gasto conhecido exige data de leitura.")
        if spend_at is not None:
            spend_at = spend_at if spend_at.tzinfo is not None else spend_at.replace(tzinfo=timezone.utc)
            if spend_at > datetime.now(timezone.utc):
                raise DomainError("observed_spend_at_future", "Leitura de gasto no futuro não é aceita.")
        with self._scoped(context) as cur:
            key = (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency)
            current = cur.execute(f"SELECT version FROM {SCHEMA}.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s FOR UPDATE", key).fetchone()
            current_version = int(current["version"]) if current else 0
            if expected_version is not None and expected_version != current_version:
                raise ConflictError()
            row = cur.execute(f"INSERT INTO {SCHEMA}.budget_envelopes(operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,limit_amount,observed_spend,pending_estimate,safety_margin,policy_revision,observed_spend_at,observed_spend_status,spend_tolerance_seconds,native_limit_verified,containment_action,version,updated_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency) DO UPDATE SET limit_amount=EXCLUDED.limit_amount,observed_spend=EXCLUDED.observed_spend,pending_estimate=EXCLUDED.pending_estimate,safety_margin=EXCLUDED.safety_margin,policy_revision=EXCLUDED.policy_revision,observed_spend_at=EXCLUDED.observed_spend_at,observed_spend_status=EXCLUDED.observed_spend_status,spend_tolerance_seconds=EXCLUDED.spend_tolerance_seconds,native_limit_verified=EXCLUDED.native_limit_verified,containment_action=EXCLUDED.containment_action,version=custom_amazonrobot.budget_envelopes.version+1,updated_by=EXCLUDED.updated_by,updated_at=now() RETURNING operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,limit_amount,observed_spend,pending_estimate,safety_margin,policy_revision,economic_model,economic_status,economic_valid_until,observed_spend_at,observed_spend_status,spend_tolerance_seconds,native_limit_verified,containment_action,version,updated_by,updated_at", (*key, limit_value, spend_value, pending_value, margin_value, policy_revision.strip(), spend_at, spend_status, spend_tolerance_seconds, native_limit_verified, containment_action.strip(), current_version + 1, actor_id.strip())).fetchone()
            assert row is not None
            return self._response(row)

    def get_budget_envelope(self, context: Any, *, envelope_ref: str, period_start: str,
                            period_end: str, currency: str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        period_start, period_end = _period_values(period_start, period_end)
        currency = str(currency).upper().strip()
        with self._scoped(context) as cur:
            key = (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency)
            row = cur.execute(f"SELECT operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,limit_amount,observed_spend,pending_estimate,safety_margin,policy_revision,economic_model,economic_status,economic_valid_until,observed_spend_at,observed_spend_status,spend_tolerance_seconds,native_limit_verified,containment_action,version,updated_by,updated_at FROM {SCHEMA}.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s", key).fetchone()
            if not row:
                return None
            reserved = cur.execute(f"SELECT COALESCE(sum(amount),0) AS reserved FROM {SCHEMA}.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s AND status IN ('reserved','unknown')", key).fetchone()["reserved"]
            result = self._response(row)
            result["reserved"] = _json(reserved)
            raw_available = row["limit_amount"] - (row["observed_spend"] or 0) - row["pending_estimate"] - reserved - row["safety_margin"]
            observed_at = row["observed_spend_at"]
            age_seconds = None if observed_at is None else max(0, int((datetime.now(timezone.utc) - observed_at).total_seconds()))
            status = row["observed_spend_status"]
            monitoring_status = "unknown" if status == "unknown" or row["observed_spend"] is None or age_seconds is None else "stale" if age_seconds > row["spend_tolerance_seconds"] else "current"
            result["spend_age_seconds"] = age_seconds
            result["monitoring_status"] = monitoring_status
            result["available_exposure"] = _json(raw_available) if monitoring_status == "current" else None
            result["raw_available_exposure"] = _json(raw_available)
            native_limit_unverified = not bool(row["native_limit_verified"])
            result["increase_blocked"] = monitoring_status != "current" or native_limit_unverified
            result["containment"] = row["containment_action"] if (monitoring_status != "current" or native_limit_unverified) else "none"
            freshness_risk = "spend_unknown" if monitoring_status == "unknown" else "stale_spend" if monitoring_status == "stale" else None
            result["risk_reasons"] = ([freshness_risk] if freshness_risk else []) + (["native_limit_unverified"] if native_limit_unverified else [])
            valid_until = row["economic_valid_until"]
            result["economic_current"] = bool(row["economic_status"] == "published" and valid_until is not None and valid_until >= datetime.now(timezone.utc).date())
            result["investment_ready"] = bool(result["economic_current"] and not (row["economic_model"] or {}).get("gaps"))
            result["external_mutation"] = False
            return result

    def update_budget_observation(self, context: Any, *, envelope_ref: str, period_start: str,
                                 period_end: str, currency: str, observed_spend: Any,
                                 pending_estimate: Any, observed_spend_status: str,
                                 observed_spend_at: datetime, spend_tolerance_seconds: int,
                                 native_limit_verified: bool, expected_version: int,
                                 actor_id: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if observed_spend_status not in {"known", "estimated", "unknown"}:
            raise DomainError("observed_spend_status_invalid", "Status de gasto observado inválido.")
        if not isinstance(observed_spend_at, datetime):
            raise DomainError("observed_spend_at_required", "Leitura exige data de observação.")
        normalized_observed_at = (observed_spend_at if observed_spend_at.tzinfo is not None
                                  else observed_spend_at.replace(tzinfo=timezone.utc))
        if normalized_observed_at > datetime.now(timezone.utc):
            raise DomainError("observed_spend_at_future", "Leitura de gasto no futuro não é aceita.")
        if observed_spend_status == "unknown" and observed_spend is not None:
            raise DomainError("observed_spend_status_invalid", "Gasto desconhecido não pode carregar valor.")
        if observed_spend_status != "unknown" and observed_spend is None:
            raise DomainError("observed_spend_status_invalid", "Gasto conhecido exige valor.")
        if not isinstance(spend_tolerance_seconds, int) or isinstance(spend_tolerance_seconds, bool) or spend_tolerance_seconds < 0:
            raise DomainError("spend_tolerance_invalid", "Tolerância de gasto inválida.")
        if not isinstance(native_limit_verified, bool) or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("monitoring_policy_invalid", "Leitura exige ator e limite booleano.")
        spend_value = _money(observed_spend, "observed_spend_invalid", allow_none=True)
        pending_value = _money(pending_estimate, "pending_estimate_invalid")
        assert pending_value is not None
        period_start, period_end = _period_values(period_start, period_end)
        currency = str(currency).upper().strip()
        columns = "operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,limit_amount,observed_spend,pending_estimate,safety_margin,policy_revision,economic_model,economic_status,economic_valid_until,observed_spend_at,observed_spend_status,spend_tolerance_seconds,native_limit_verified,containment_action,version,updated_by,updated_at"
        with self._scoped(context) as cur:
            key = (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency)
            row = cur.execute(f"UPDATE {SCHEMA}.budget_envelopes SET observed_spend=%s,pending_estimate=%s,observed_spend_at=%s,observed_spend_status=%s,spend_tolerance_seconds=%s,native_limit_verified=%s,version=version+1,updated_by=%s,updated_at=now() WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s AND version=%s RETURNING {columns}", (spend_value, pending_value, normalized_observed_at, observed_spend_status, spend_tolerance_seconds, native_limit_verified, actor_id.strip(), *key, expected_version)).fetchone()
            if not row:
                current = cur.execute(f"SELECT version FROM {SCHEMA}.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s", key).fetchone()
                if not current:
                    raise DomainError("budget_envelope_not_found", "Envelope de orçamento não encontrado.")
                raise ConflictError("Leitura econômica foi alterada; recarregue antes de atualizar.")
            result = self._response(row)
            reserved = cur.execute(f"SELECT COALESCE(sum(amount),0) AS reserved FROM {SCHEMA}.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s AND status IN ('reserved','unknown')", key).fetchone()["reserved"]
            raw_available = row["limit_amount"] - (row["observed_spend"] or 0) - row["pending_estimate"] - reserved - row["safety_margin"]
            age_seconds = max(0, int((datetime.now(timezone.utc) - row["observed_spend_at"]).total_seconds()))
            monitoring_status = "stale" if age_seconds > row["spend_tolerance_seconds"] else "current"
            result["spend_age_seconds"] = age_seconds
            result["monitoring_status"] = monitoring_status
            result["available_exposure"] = _json(raw_available) if monitoring_status == "current" else None
            result["raw_available_exposure"] = _json(raw_available)
            native_limit_unverified = not bool(row["native_limit_verified"])
            result["increase_blocked"] = monitoring_status != "current" or native_limit_unverified
            result["containment"] = row["containment_action"] if (monitoring_status != "current" or native_limit_unverified) else "none"
            freshness_risk = "spend_unknown" if monitoring_status == "unknown" else "stale_spend" if monitoring_status == "stale" else None
            result["risk_reasons"] = ([freshness_risk] if freshness_risk else []) + (["native_limit_unverified"] if native_limit_unverified else [])
            result["external_mutation"] = False
            return result

    def link_budget_economic_model(self, context: Any, *, envelope_ref: str, period_start: str,
                                   period_end: str, currency: str, model_ref: str,
                                   status: str, valid_until: str | None,
                                   costs_considered: list[str], gaps: list[str],
                                   source_refs: list[str], actor_id: str,
                                   expected_version: int) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(model_ref, str) or not model_ref.strip() or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("economic_model_invalid", "Modelo e ator são obrigatórios.")
        if status not in {"published", "estimated", "stale"}:
            raise DomainError("economic_model_invalid", "Status econômico inválido.")
        if not isinstance(expected_version, int) or isinstance(expected_version, bool) or expected_version < 1:
            raise DomainError("economic_model_version_invalid", "Versão econômica inválida.")
        if not all(isinstance(item, str) and item.strip() for values in (costs_considered, gaps, source_refs) for item in values):
            raise DomainError("economic_model_invalid", "Custos, lacunas e fontes devem ser textos.")
        valid_date = None
        if valid_until is not None:
            valid_date, _ = _period_values(valid_until, valid_until)
        if status == "published" and (valid_date is None or not costs_considered or gaps):
            raise DomainError("economic_model_incomplete", "Modelo publicado exige validade, custos e nenhuma lacuna.")
        model = {"model_ref": model_ref.strip(), "costs_considered": list(dict.fromkeys(item.strip() for item in costs_considered)),
                 "gaps": list(dict.fromkeys(item.strip() for item in gaps)), "source_refs": list(dict.fromkeys(item.strip() for item in source_refs))}
        period_start, period_end = _period_values(period_start, period_end)
        currency = str(currency).upper().strip()
        columns = "operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,limit_amount,observed_spend,pending_estimate,safety_margin,policy_revision,economic_model,economic_status,economic_valid_until,version,updated_by,updated_at"
        with self._scoped(context) as cur:
            key = (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency)
            row = cur.execute(f"UPDATE {SCHEMA}.budget_envelopes SET economic_model=%s,economic_status=%s,economic_valid_until=%s,version=version+1,updated_by=%s,updated_at=now() WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s AND version=%s RETURNING {columns}", (Jsonb(model), status, valid_date, actor_id.strip(), *key, expected_version)).fetchone()
            if not row:
                current = cur.execute(f"SELECT version FROM {SCHEMA}.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s", key).fetchone()
                if not current:
                    raise DomainError("budget_envelope_not_found", "Envelope de orçamento não encontrado.")
                raise ConflictError("Envelope econômico foi alterado; recarregue antes de atualizar.")
            result = self._response(row)
            result["economic_current"] = bool(status == "published" and valid_date is not None and datetime.strptime(valid_date, "%Y-%m-%d").date() >= datetime.now(timezone.utc).date())
            result["investment_ready"] = bool(result["economic_current"] and not model["gaps"])
            result["external_mutation"] = False
            return result

    def reserve_budget(self, context: Any, *, envelope_ref: str, period_start: str,
                       period_end: str, currency: str, amount: Any,
                       reservation_ref: str, idempotency_key: str,
                       limit_amount: Any, policy_revision: str,
                       actor_id: str, observed_spend: Any = None,
                       pending_estimate: Any = 0, safety_margin: Any = 0,
                       reservation_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(reservation_ref, str) or not reservation_ref.strip() or not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise DomainError("reservation_identity_required", "Reserva precisa de referência e chave idempotente.")
        if not isinstance(policy_revision, str) or not policy_revision.strip() or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("budget_envelope_invalid", "Política e ator são obrigatórios.")
        period_start, period_end = _period_values(period_start, period_end)
        currency = str(currency).upper().strip()
        if len(currency) != 3 or not currency.isalpha():
            raise DomainError("currency_invalid", "Moeda inválida.")
        amount_value = _money(amount, "reservation_amount_invalid")
        limit_value = _money(limit_amount, "limit_invalid")
        spend_value = _money(observed_spend, "observed_spend_invalid", allow_none=True)
        pending_value = _money(pending_estimate, "pending_estimate_invalid")
        margin_value = _money(safety_margin, "safety_margin_invalid")
        assert amount_value is not None and limit_value is not None and pending_value is not None and margin_value is not None
        if amount_value <= 0:
            raise DomainError("reservation_amount_invalid", "Reserva deve ser positiva.")
        reservation_id = reservation_id or uuid4()
        with self._scoped(context) as cur:
            prior = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,reservation_ref,amount,status,idempotency_key,external_reference,version,created_by,created_at,updated_at FROM {SCHEMA}.budget_reservations WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
            if prior:
                prior_scope = (prior["account_id"], prior["marketplace_id"], prior["envelope_ref"], str(prior["period_start"]), str(prior["period_end"]), prior["currency"])
                if prior_scope != (account_id, marketplace_id, envelope_ref, period_start, period_end, currency):
                    raise DomainError("idempotency_scope_conflict", "Chave de reserva já pertence a outro contexto.")
                return self._response(prior)
            key = (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency)
            other_currency = cur.execute(f"SELECT currency FROM {SCHEMA}.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency<>%s LIMIT 1", key).fetchone()
            if other_currency:
                raise DomainError("currency_mismatch", "Envelope possui moeda incompatível.")
            cur.execute(f"INSERT INTO {SCHEMA}.budget_envelopes(operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,limit_amount,observed_spend,pending_estimate,safety_margin,policy_revision,updated_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", (*key, limit_value, spend_value, pending_value, margin_value, policy_revision.strip(), actor_id.strip()))
            envelope = cur.execute(f"SELECT limit_amount,observed_spend,pending_estimate,safety_margin,policy_revision FROM {SCHEMA}.budget_envelopes WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s FOR UPDATE", key).fetchone()
            assert envelope is not None
            if envelope["policy_revision"] != policy_revision.strip():
                raise DomainError("policy_changed", "Política de orçamento mudou; recarregue o envelope.")
            reserved = cur.execute(f"SELECT COALESCE(sum(amount),0) AS reserved FROM {SCHEMA}.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s AND status IN ('reserved','unknown')", key).fetchone()["reserved"]
            available = envelope["limit_amount"] - (envelope["observed_spend"] or 0) - envelope["pending_estimate"] - envelope["safety_margin"] - reserved
            if amount_value > available:
                raise DomainError("budget_exceeded", "Reserva excede o limite do envelope.")
            row = cur.execute(f"INSERT INTO {SCHEMA}.budget_reservations(id,operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,reservation_ref,amount,status,idempotency_key,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'reserved',%s,%s) RETURNING id,operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,reservation_ref,amount,status,idempotency_key,external_reference,version,created_by,created_at,updated_at", (reservation_id, *key, reservation_ref.strip(), amount_value, idempotency_key, actor_id.strip())).fetchone()
            assert row is not None
            return self._response(row)

    def list_budget_reservations(self, context: Any, *, envelope_ref: str, period_start: str,
                                 period_end: str, currency: str) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        period_start, period_end = _period_values(period_start, period_end)
        currency = str(currency).upper().strip()
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,reservation_ref,amount,status,idempotency_key,external_reference,version,created_by,created_at,updated_at FROM {SCHEMA}.budget_reservations WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND envelope_ref=%s AND period_start=%s AND period_end=%s AND currency=%s ORDER BY created_at,id", (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency)).fetchall()
            return [self._response(row) for row in rows]

    def reconcile_budget_reservation(self, context: Any, reservation_id: UUID | str, *, outcome: str,
                                     expected_version: int, external_reference: str | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        status_map = {"confirmed": "consumed", "unknown": "unknown", "failed": "released", "released": "released"}
        if outcome not in status_map:
            raise DomainError("invalid_budget_reconciliation", "Resultado de reserva inválido.")
        with self._scoped(context) as cur:
            columns = "id,operation_id,account_id,marketplace_id,envelope_ref,period_start,period_end,currency,reservation_ref,amount,status,idempotency_key,external_reference,version,created_by,created_at,updated_at"
            row = cur.execute(f"SELECT {columns} FROM {SCHEMA}.budget_reservations WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s FOR UPDATE", (str(reservation_id), operation_id, account_id, marketplace_id)).fetchone()
            if not row:
                raise DomainError("reservation_not_found", "Reserva não encontrada no contexto autorizado.")
            if row["version"] != expected_version:
                raise ConflictError()
            target = status_map[outcome]
            if row["status"] == target and (external_reference is None or row["external_reference"] == external_reference):
                return self._response(row)
            updated = cur.execute(f"UPDATE {SCHEMA}.budget_reservations SET status=%s,external_reference=%s,version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING {columns}", (target, external_reference, str(reservation_id), operation_id, account_id, marketplace_id, expected_version)).fetchone()
            if not updated:
                raise ConflictError()
            return self._response(updated)

    def get_checkpoint(self, context: Any, provider: str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not provider.strip():
            raise DomainError("provider_required", "Provider é obrigatório.")
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT operation_id,account_id,marketplace_id,provider,next_token,status,items_seen,last_error_code,created_at,updated_at FROM {SCHEMA}.sync_checkpoints WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND provider=%s", (operation_id, account_id, marketplace_id, provider)).fetchone()
            return self._response(row) if row else None

    def save_checkpoint(self, context: Any, provider: str, *, next_token: str | None, status: str, items_seen: int, last_error_code: str | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not provider.strip():
            raise DomainError("provider_required", "Provider é obrigatório.")
        if status not in {"partial", "completed", "failed"}:
            raise DomainError("invalid_checkpoint_status", "Status de checkpoint inválido.")
        if not isinstance(items_seen, int) or isinstance(items_seen, bool) or items_seen < 0:
            raise DomainError("invalid_items_seen", "items_seen deve ser inteiro não negativo.")
        with self._scoped(context) as cur:
            cur.execute(f"INSERT INTO {SCHEMA}.sync_checkpoints(operation_id,account_id,marketplace_id,provider,next_token,status,items_seen,last_error_code) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (operation_id,account_id,marketplace_id,provider) DO UPDATE SET next_token=CASE WHEN EXCLUDED.status='failed' AND EXCLUDED.next_token IS NULL THEN {SCHEMA}.sync_checkpoints.next_token ELSE EXCLUDED.next_token END,status=EXCLUDED.status,items_seen=EXCLUDED.items_seen,last_error_code=EXCLUDED.last_error_code,updated_at=now()", (operation_id, account_id, marketplace_id, provider, next_token, status, items_seen, last_error_code))
            row = cur.execute(f"SELECT operation_id,account_id,marketplace_id,provider,next_token,status,items_seen,last_error_code,created_at,updated_at FROM {SCHEMA}.sync_checkpoints WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND provider=%s", (operation_id, account_id, marketplace_id, provider)).fetchone()
            assert row is not None
            return self._response(row)

    @staticmethod
    def _knowledge_columns() -> str:
        return ("id,operation_id,account_id,marketplace_id,rule_ref,revision,source_ref,source_kind,"
                "consulted_at,scope,status,summary,support_refs,affected_decisions,supersedes_id,"
                "idempotency_key,created_by,created_at,updated_at,version")

    @staticmethod
    def _knowledge_payload(*, rule_ref: str, revision: int, source_ref: str | None,
                           source_kind: str, consulted_at: Any, scope: Mapping[str, Any],
                           status: str, summary: str, support_refs: list[str],
                           affected_decisions: list[str]) -> dict[str, Any]:
        from .rules import RuleError, register_rule
        try:
            normalized = register_rule({
                "rule_id": rule_ref, "version": f"v{revision}", "source_ref": source_ref,
                "source_kind": source_kind,
                "consulted_at": consulted_at.isoformat() if hasattr(consulted_at, "isoformat") else consulted_at,
                "scope": scope, "status": status, "summary": summary,
                "support_refs": support_refs, "affected_decisions": affected_decisions,
            })
        except RuleError as exc:
            raise DomainError("knowledge_rule_invalid", f"Regra inválida: {exc.code}.") from exc
        return normalized

    @classmethod
    def _knowledge_response(cls, row: Mapping[str, Any]) -> dict[str, Any]:
        result = cls._response(row)
        revision = result.pop("revision")
        result["rule_id"] = result.pop("rule_ref")
        result["version"] = f"v{revision}"
        result["revision"] = revision
        result["execution_effect"] = False
        result["authorization_unchanged"] = True
        result["reassessment_required"] = bool(result.get("affected_decisions"))
        result.setdefault("reassessment_task_ids", [])
        return result

    def create_knowledge_rule(self, context: Any, *, rule_ref: str, source_ref: str | None,
                              source_kind: str, consulted_at: datetime, scope: Mapping[str, Any],
                              status: str = "draft", summary: str, support_refs: list[str] | None = None,
                              affected_decisions: list[str] | None = None, idempotency_key: str | None = None,
                              actor_id: str, rule_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(rule_ref, str) or not rule_ref.strip() or not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("knowledge_rule_invalid", "Regra e ator são obrigatórios.")
        if not isinstance(consulted_at, datetime):
            raise DomainError("knowledge_rule_invalid", "consulted_at deve ser datetime.")
        normalized = self._knowledge_payload(rule_ref=rule_ref.strip(), revision=1, source_ref=source_ref,
                                             source_kind=source_kind, consulted_at=consulted_at, scope=scope,
                                             status=status, summary=summary, support_refs=list(support_refs or []),
                                             affected_decisions=list(affected_decisions or []))
        rule_id = rule_id or uuid4()
        columns = self._knowledge_columns()
        with self._scoped(context) as cur:
            if idempotency_key:
                prior = cur.execute(f"SELECT {columns} FROM {SCHEMA}.knowledge_rules WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
                if prior:
                    if prior["account_id"] != account_id or prior["marketplace_id"] != marketplace_id or prior["rule_ref"] != rule_ref.strip():
                        raise DomainError("idempotency_scope_conflict", "Chave de regra já pertence a outro contexto.")
                    return self._knowledge_response(prior)
            row = cur.execute(
                f"INSERT INTO {SCHEMA}.knowledge_rules({columns}) VALUES (%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s,%s,%s,NULL,%s,%s,now(),now(),1) RETURNING {columns}",
                (rule_id, operation_id, account_id, marketplace_id, rule_ref.strip(), normalized["source_ref"],
                 normalized["source_kind"], consulted_at, Jsonb(normalized["scope"]), normalized["status"],
                 normalized["summary"], Jsonb(normalized["support_refs"]), Jsonb(normalized["affected_decisions"]),
                 idempotency_key, actor_id.strip())).fetchone()
            assert row is not None
            return self._knowledge_response(row)

    def get_knowledge_rule(self, context: Any, rule_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        columns = self._knowledge_columns()
        with self._scoped(context) as cur:
            row = cur.execute(f"SELECT {columns} FROM {SCHEMA}.knowledge_rules WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(rule_id), operation_id, account_id, marketplace_id)).fetchone()
            return self._knowledge_response(row) if row else None

    def list_knowledge_rules(self, context: Any, *, rule_ref: str | None = None,
                             status: str | None = None, latest_only: bool = True) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        columns = self._knowledge_columns()
        predicates = ["operation_id=%s", "account_id=%s", "marketplace_id=%s"]
        params: list[Any] = [operation_id, account_id, marketplace_id]
        if rule_ref:
            predicates.append("rule_ref=%s")
            params.append(rule_ref)
        if status:
            predicates.append("status=%s")
            params.append(status)
        latest = "" if not latest_only else " AND revision=(SELECT max(k2.revision) FROM custom_amazonrobot.knowledge_rules k2 WHERE k2.operation_id=knowledge_rules.operation_id AND k2.account_id=knowledge_rules.account_id AND k2.marketplace_id=knowledge_rules.marketplace_id AND k2.rule_ref=knowledge_rules.rule_ref)"
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT {columns} FROM {SCHEMA}.knowledge_rules WHERE {' AND '.join(predicates)}{latest} ORDER BY rule_ref,revision", params).fetchall()
            return [self._knowledge_response(row) for row in rows]

    def create_knowledge_rule_revision(self, context: Any, rule_id: UUID | str, *, expected_revision: int,
                                       source_ref: str | None, source_kind: str, consulted_at: datetime,
                                       scope: Mapping[str, Any], status: str = "draft", summary: str,
                                       support_refs: list[str] | None = None, affected_decisions: list[str] | None = None,
                                       idempotency_key: str | None = None, actor_id: str,
                                       revision_id: UUID | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(expected_revision, int) or isinstance(expected_revision, bool) or expected_revision < 1:
            raise DomainError("knowledge_rule_revision_invalid", "Revisão esperada inválida.")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("actor_required", "A revisão precisa identificar o ator.")
        columns = self._knowledge_columns()
        with self._scoped(context) as cur:
            previous = cur.execute(f"SELECT {columns} FROM {SCHEMA}.knowledge_rules WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s FOR UPDATE", (str(rule_id), operation_id, account_id, marketplace_id)).fetchone()
            if not previous:
                raise DomainError("knowledge_rule_not_found", "Regra não encontrada no contexto autorizado.")
            if previous["revision"] != expected_revision:
                raise ConflictError("A regra mudou; recarregue antes de revisar.")
            latest = cur.execute(
                f"SELECT max(revision) AS revision FROM {SCHEMA}.knowledge_rules WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND rule_ref=%s",
                (operation_id, account_id, marketplace_id, previous["rule_ref"]),
            ).fetchone()
            if latest and latest["revision"] != expected_revision:
                raise ConflictError("A regra mudou; recarregue antes de revisar.")
            next_revision = expected_revision + 1
            normalized = self._knowledge_payload(rule_ref=previous["rule_ref"], revision=next_revision,
                                                 source_ref=source_ref, source_kind=source_kind,
                                                 consulted_at=consulted_at, scope=scope, status=status,
                                                 summary=summary, support_refs=list(support_refs or []),
                                                 affected_decisions=list(affected_decisions or []))
            if idempotency_key:
                prior = cur.execute(f"SELECT {columns} FROM {SCHEMA}.knowledge_rules WHERE operation_id=%s AND idempotency_key=%s", (operation_id, idempotency_key)).fetchone()
                if prior:
                    if prior["account_id"] != account_id or prior["marketplace_id"] != marketplace_id or prior["rule_ref"] != previous["rule_ref"] or prior["revision"] != next_revision:
                        raise DomainError("idempotency_scope_conflict", "Chave de revisão já pertence a outro contexto.")
                    return self._knowledge_response(prior)
            revision_id = revision_id or uuid4()
            cur.execute(f"UPDATE {SCHEMA}.knowledge_rules SET status=CASE WHEN status='retired' THEN status ELSE 'stale' END,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s", (str(rule_id), operation_id, account_id, marketplace_id))
            row = cur.execute(
                f"INSERT INTO {SCHEMA}.knowledge_rules({columns}) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now(),now(),1) RETURNING {columns}",
                (revision_id, operation_id, account_id, marketplace_id, previous["rule_ref"], next_revision,
                 normalized["source_ref"], normalized["source_kind"], consulted_at, Jsonb(normalized["scope"]),
                 normalized["status"], normalized["summary"], Jsonb(normalized["support_refs"]),
                 Jsonb(normalized["affected_decisions"]), previous["id"], idempotency_key, actor_id.strip())).fetchone()
            assert row is not None
            response = self._knowledge_response(row)
            task_ids: list[str] = []
            for decision_ref in normalized["affected_decisions"]:
                try:
                    case_id = UUID(str(decision_ref))
                except (ValueError, TypeError):
                    # Affected listings or external decision references remain
                    # explicit in affected_decisions until a case is opened.
                    continue
                parent = cur.execute(
                    f"SELECT id FROM {SCHEMA}.cases WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s",
                    (str(case_id), operation_id, account_id, marketplace_id)).fetchone()
                if not parent:
                    continue
                task_id = uuid5(NAMESPACE_URL, f"team-amazon:rule-reassessment:{row['id']}:{case_id}")
                cur.execute(
                    f"INSERT INTO {SCHEMA}.tasks(id,case_id,operation_id,account_id,marketplace_id,title,assignee,criterion,priority,depends_on) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING",
                    (task_id, str(case_id), operation_id, account_id, marketplace_id,
                     f"Reavaliar decisão após atualização da regra {previous['rule_ref']}", "operator",
                     "Registrar evidência da reavaliação antes de concluir.", 1, []),
                )
                task_ids.append(str(task_id))
            response["reassessment_task_ids"] = task_ids
            return response

    def retire_knowledge_rule(self, context: Any, rule_id: UUID | str, *, expected_revision: int,
                              actor_id: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("actor_required", "A invalidação precisa identificar o ator.")
        with self._scoped(context) as cur:
            columns = self._knowledge_columns()
            row = cur.execute(f"UPDATE {SCHEMA}.knowledge_rules SET status='retired',version=version+1,updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND revision=%s RETURNING {columns}", (str(rule_id), operation_id, account_id, marketplace_id, expected_revision)).fetchone()
            if not row:
                raise ConflictError("Regra ausente ou revisão desatualizada.")
            return self._knowledge_response(row)

    def dashboard_snapshot(self, context: Any) -> dict[str, list[dict[str, Any]]]:
        """Read the dashboard collections in one context-bound transaction.

        The explicit predicates remain intentional even when the connection
        role bypasses RLS. Products are restricted to active (not archived)
        rows for the dashboard snapshot.
        """
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._lock:
            self.connect()
            assert self.conn is not None
            scope = (operation_id, account_id, marketplace_id)
            queries = [
                f"SELECT id,operation_id,account_id,marketplace_id,name,asin,sku,currency,attributes,observed,archived,version,created_at,updated_at FROM {SCHEMA}.products WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND NOT archived ORDER BY created_at,id",
                f"SELECT id,operation_id,account_id,marketplace_id,report,hypothesis,scope,evidence_refs,workflow,status,verified,version,created_at,updated_at FROM {SCHEMA}.cases WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,id",
                f"SELECT id,case_id,operation_id,account_id,marketplace_id,title,assignee,criterion,status,priority,depends_on,version,created_at,updated_at FROM {SCHEMA}.tasks WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,id",
                f"SELECT id,case_id,operation_id,account_id,marketplace_id,offer_ref,revision,payload,status,created_at FROM {SCHEMA}.proposals WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,id",
                f"SELECT id,operation_id,account_id,marketplace_id,source_type,source_ref,checksum,classification,status,observed_at,collected_at,metadata,version FROM {SCHEMA}.evidences WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY collected_at,id",
            ]
            cursors: list[Any] = []
            scope_cursor: Any = None
            try:
                # Queue SET LOCAL and all reads before pipeline synchronization.
                with self.conn.pipeline():
                    with self.conn.transaction():
                        scope_cursor = self.conn.cursor()
                        scope_cursor.execute("SELECT set_config('app.operation_id', %s, true), set_config('app.account_id', %s, true), set_config('app.marketplace_id', %s, true)", scope)
                        for query in queries:
                            cursor = self.conn.cursor()
                            cursor.execute(query, scope)
                            cursors.append(cursor)
                fetched = [cursor.fetchall() for cursor in cursors]
                return {"products": [self._response(row) for row in fetched[0]], "cases": [self._response(row) for row in fetched[1]], "tasks": [self._response(row) for row in fetched[2]], "proposals": [self._response(row) for row in fetched[3]], "evidences": [self._response(row) for row in fetched[4]]}
            finally:
                for cursor in cursors + ([scope_cursor] if scope_cursor is not None else []):
                    cursor.close()

    def get_onboarding_session(self, context: Any, *, session_id: str = "default") -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"SELECT operation_id,account_id,marketplace_id,session_id,state,revision,status,updated_by,created_at,updated_at FROM {SCHEMA}.onboarding_sessions WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND session_id=%s",
                (operation_id, account_id, marketplace_id, session_id),
            ).fetchone()
            return self._response(row) if row else None

    def save_onboarding_session(self, context: Any, *, session_id: str = "default",
                                state: Mapping[str, Any], expected_revision: int | None,
                                actor_id: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise DomainError("actor_required", "A sessão de onboarding exige ator autenticado.")
        next_revision = int(state.get("revision", 1))
        next_status = str(state.get("status", "draft"))
        safe_state = _json(state)
        with self._scoped(context) as cur:
            if expected_revision is None:
                row = cur.execute(
                    f"INSERT INTO {SCHEMA}.onboarding_sessions(operation_id,account_id,marketplace_id,session_id,state,revision,status,updated_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (operation_id,account_id,marketplace_id,session_id) DO NOTHING RETURNING operation_id,account_id,marketplace_id,session_id,state,revision,status,updated_by,created_at,updated_at",
                    (operation_id, account_id, marketplace_id, session_id, Jsonb(safe_state), next_revision, next_status, actor_id.strip()),
                ).fetchone()
                if not row:
                    raise ConflictError("A sessão de onboarding já foi iniciada; recarregue antes de continuar.")
                return self._response(row)
            row = cur.execute(
                f"UPDATE {SCHEMA}.onboarding_sessions SET state=%s,revision=%s,status=%s,updated_by=%s,updated_at=now() WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND session_id=%s AND revision=%s RETURNING operation_id,account_id,marketplace_id,session_id,state,revision,status,updated_by,created_at,updated_at",
                (Jsonb(safe_state), next_revision, next_status, actor_id.strip(), operation_id, account_id, marketplace_id, session_id, expected_revision),
            ).fetchone()
            if not row:
                raise ConflictError("A sessão de onboarding mudou no servidor; atualize antes de continuar.")
            return self._response(row)

    def enqueue_agent_job(self, context: Any, *, specialty: str, payload: Mapping[str, Any],
                          case_id: UUID | str | None = None, task_id: UUID | str | None = None,
                          agent_version: str = "v1", currency: str = "USD",
                          idempotency_key: str | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        job_id = uuid4()
        safe_payload = _json(payload)
        response = {
            "id": str(job_id), "operation_id": operation_id, "account_id": account_id,
            "marketplace_id": marketplace_id, "case_id": str(case_id) if case_id else None,
            "task_id": str(task_id) if task_id else None, "specialty": specialty,
            "agent_version": agent_version, "payload": safe_payload, "status": "queued",
            "steps": 0, "cost": None, "currency": currency, "cost_status": "unknown",
            "usage_event_id": None, "result": {}, "error": None, "version": 1,
        }
        with self._scoped(context) as cur:
            existing = self._claim_idempotency(cur, operation_id, account_id, marketplace_id, idempotency_key, "agent_job", job_id, response)
            if existing:
                return existing
            row = cur.execute(
                f"INSERT INTO {SCHEMA}.agent_jobs(id,operation_id,account_id,marketplace_id,case_id,task_id,specialty,agent_version,payload,currency,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,operation_id,account_id,marketplace_id,case_id,task_id,specialty,agent_version,payload,status,steps,cost,currency,cost_status,usage_event_id,result,error,version,created_at,started_at,completed_at,updated_at",
                (job_id, operation_id, account_id, marketplace_id, str(case_id) if case_id else None, str(task_id) if task_id else None, specialty, agent_version, Jsonb(safe_payload), currency, idempotency_key),
            ).fetchone()
            return self._response(row)

    def get_agent_job(self, context: Any, job_id: UUID | str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,case_id,task_id,specialty,agent_version,payload,status,steps,cost,currency,cost_status,usage_event_id,result,error,version,created_at,started_at,completed_at,updated_at FROM {SCHEMA}.agent_jobs WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s",
                (str(job_id), operation_id, account_id, marketplace_id),
            ).fetchone()
            return self._response(row) if row else None

    def list_agent_jobs(self, context: Any, *, status: str | None = None, case_id: UUID | str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,case_id,task_id,specialty,agent_version,payload,status,steps,cost,currency,cost_status,usage_event_id,result,error,version,created_at,started_at,completed_at,updated_at FROM {SCHEMA}.agent_jobs WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND (%s::text IS NULL OR status=%s) AND (%s::text IS NULL OR case_id=%s::uuid) ORDER BY created_at DESC,id",
                (operation_id, account_id, marketplace_id, status, status, str(case_id) if case_id else None, str(case_id) if case_id else None),
            ).fetchall()
            return [self._response(row) for row in rows]

    def claim_next_agent_job(self, context: Any, *, stale_seconds: int | None = None) -> dict[str, Any] | None:
        """Atomically claim one queued job for a worker.

        ``FOR UPDATE SKIP LOCKED`` prevents two daemon instances from running
        the same job while retaining the context/RLS boundary of the scoped
        transaction. A job left in ``running`` by a terminated worker is
        reclaimable after the configured lease, so a restart does not strand
        work permanently.
        """
        operation_id, account_id, marketplace_id = _context_values(context)
        if stale_seconds is None:
            try:
                stale_seconds = int(os.getenv("TEAM_AMAZON_WORKER_STALE_SECONDS", "900"))
            except ValueError:
                stale_seconds = 900
        stale_seconds = max(30, int(stale_seconds))
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""UPDATE {SCHEMA}.agent_jobs AS target
                SET status='running', started_at=now(), completed_at=NULL, error=NULL,
                    version=target.version+1, updated_at=now()
                WHERE target.id = (
                    SELECT candidate.id FROM {SCHEMA}.agent_jobs AS candidate
                    WHERE candidate.operation_id=%s AND candidate.account_id=%s
                      AND candidate.marketplace_id=%s
                      AND (candidate.status='queued' OR
                           (candidate.status='running' AND candidate.updated_at < now() - (%s * interval '1 second')))
                      AND NOT EXISTS (
                          SELECT 1
                          FROM jsonb_array_elements_text(
                              CASE WHEN jsonb_typeof(candidate.payload->'depends_on') = 'array'
                                   THEN candidate.payload->'depends_on' ELSE '[]'::jsonb END
                          ) AS dependency(task_id)
                          WHERE NOT EXISTS (
                              SELECT 1
                              FROM {SCHEMA}.agent_jobs AS dependency_job
                              WHERE dependency_job.case_id = candidate.case_id
                                AND dependency_job.payload->>'orchestrator_task_id' = dependency.task_id
                                AND dependency_job.status = 'completed'
                          )
                      )
                    ORDER BY candidate.created_at, candidate.id
                    FOR UPDATE SKIP LOCKED LIMIT 1
                )
                RETURNING target.id,target.operation_id,target.account_id,target.marketplace_id,
                    target.case_id,target.task_id,target.specialty,target.agent_version,target.payload,
                    target.status,target.steps,target.cost,target.currency,target.cost_status,
                    target.usage_event_id,target.result,target.error,target.version,target.created_at,
                    target.started_at,target.completed_at,target.updated_at""",
                (operation_id, account_id, marketplace_id, stale_seconds),
            ).fetchone()
            return self._response(row) if row else None

    def update_agent_job(self, context: Any, job_id: UUID | str, *, expected_version: int, status: str,
                         steps: int | None = None, cost: Decimal | None = None, cost_status: str | None = None,
                         usage_event_id: UUID | str | None = None, result: Mapping[str, Any] | None = None,
                         error: Mapping[str, Any] | None = None, started: bool = False, completed: bool = False) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""UPDATE {SCHEMA}.agent_jobs
                SET status=%s, steps=COALESCE(%s,steps), cost=COALESCE(%s,cost), cost_status=COALESCE(%s,cost_status),
                    usage_event_id=COALESCE(%s,usage_event_id), result=COALESCE(%s,result), error=%s,
                    started_at=CASE WHEN %s AND started_at IS NULL THEN now() ELSE started_at END,
                    completed_at=CASE WHEN %s THEN now() ELSE completed_at END,
                    version=version+1, updated_at=now()
                WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s
                RETURNING id,operation_id,account_id,marketplace_id,case_id,task_id,specialty,agent_version,payload,status,steps,cost,currency,cost_status,usage_event_id,result,error,version,created_at,started_at,completed_at,updated_at""",
                (
                    status, steps, cost, cost_status,
                    str(usage_event_id) if usage_event_id else None,
                    Jsonb(_json(result)) if result is not None else None,
                    Jsonb(_json(error)) if error is not None else None,
                    started, completed, str(job_id), operation_id, account_id, marketplace_id, expected_version,
                ),
            ).fetchone()
            if not row:
                raise ConflictError("O job de agente mudou no servidor.")
            return self._response(row)

    def create_access_grant(self, context: Any, *, user_id: str, display_name: str, role: str,
                            token_hash: str, created_by: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        grant_id = uuid4()
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.access_grants(id,operation_id,account_id,marketplace_id,user_id,display_name,role,token_hash,active,permissions_version,created_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,true,1,%s)
                ON CONFLICT (operation_id,account_id,marketplace_id,user_id) DO UPDATE
                SET display_name=EXCLUDED.display_name, role=EXCLUDED.role, token_hash=EXCLUDED.token_hash,
                    active=true, permissions_version=custom_amazonrobot.access_grants.permissions_version+1,
                    revoked_by=NULL, revoked_at=NULL, version=custom_amazonrobot.access_grants.version+1, updated_at=now()
                RETURNING id,operation_id,account_id,marketplace_id,user_id,display_name,role,active,permissions_version,created_by,revoked_by,revoked_at,version,created_at,updated_at""",
                (grant_id, operation_id, account_id, marketplace_id, user_id, display_name, role, token_hash, created_by),
            ).fetchone()
            return self._response(row)

    def list_access_grants(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,user_id,display_name,role,active,permissions_version,created_by,revoked_by,revoked_at,version,created_at,updated_at FROM {SCHEMA}.access_grants WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,user_id",
                (operation_id, account_id, marketplace_id),
            ).fetchall()
            return [self._response(row) for row in rows]

    def find_access_grant_by_token_hash(self, context: Any, token_hash: str) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,user_id,display_name,role,active,permissions_version,version FROM {SCHEMA}.access_grants WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND token_hash=%s",
                (operation_id, account_id, marketplace_id, token_hash),
            ).fetchone()
            return self._response(row) if row else None

    def revoke_access_grant(self, context: Any, grant_id: UUID | str, *, expected_version: int, revoked_by: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"UPDATE {SCHEMA}.access_grants SET active=false, permissions_version=permissions_version+1, revoked_by=%s, revoked_at=now(), version=version+1, updated_at=now() WHERE id=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,operation_id,account_id,marketplace_id,user_id,display_name,role,active,permissions_version,created_by,revoked_by,revoked_at,version,created_at,updated_at",
                (revoked_by, str(grant_id), operation_id, account_id, marketplace_id, expected_version),
            ).fetchone()
            if not row:
                raise ConflictError("Concessão não encontrada ou versão desatualizada.")
            return self._response(row)

    def configure_autonomy_rule(self, context: Any, *, rule_ref: str, action_class: str,
                                min_amount: Decimal, max_amount: Decimal, currency: str,
                                created_by: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        rule_id = uuid4()
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.autonomy_rules(id,operation_id,account_id,marketplace_id,rule_ref,action_class,min_amount,max_amount,currency,status,revision,created_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'active',1,%s)
                ON CONFLICT (operation_id,account_id,marketplace_id,rule_ref) DO UPDATE
                SET action_class=EXCLUDED.action_class, min_amount=EXCLUDED.min_amount, max_amount=EXCLUDED.max_amount,
                    currency=EXCLUDED.currency, status='active', revision=custom_amazonrobot.autonomy_rules.revision+1,
                    version=custom_amazonrobot.autonomy_rules.version+1, updated_at=now()
                RETURNING id,operation_id,account_id,marketplace_id,rule_ref,action_class,min_amount,max_amount,currency,status,revision,created_by,version,created_at,updated_at""",
                (rule_id, operation_id, account_id, marketplace_id, rule_ref, action_class, min_amount, max_amount, currency, created_by),
            ).fetchone()
            return self._response(row)

    def list_autonomy_rules(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,rule_ref,action_class,min_amount,max_amount,currency,status,revision,created_by,version,created_at,updated_at FROM {SCHEMA}.autonomy_rules WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at,rule_ref",
                (operation_id, account_id, marketplace_id),
            ).fetchall()
            return [self._response(row) for row in rows]

    def revoke_autonomy_rule(self, context: Any, rule_ref: str, *, expected_version: int) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"UPDATE {SCHEMA}.autonomy_rules SET status='revoked', revision=revision+1, version=version+1, updated_at=now() WHERE rule_ref=%s AND operation_id=%s AND account_id=%s AND marketplace_id=%s AND version=%s RETURNING id,operation_id,account_id,marketplace_id,rule_ref,action_class,min_amount,max_amount,currency,status,revision,created_by,version,created_at,updated_at",
                (rule_ref, operation_id, account_id, marketplace_id, expected_version),
            ).fetchone()
            if not row:
                raise ConflictError("Regra de autonomia não encontrada ou versão desatualizada.")
            return self._response(row)

    def record_ops_incident(self, context: Any, *, incident: Mapping[str, Any], created_by: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        row_id = uuid4()
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.ops_incidents(id,operation_id,account_id,marketplace_id,incident_id,severity,source,route,status,summary,evidence_refs,missing_data,escalation_required,observed_at,created_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (operation_id,account_id,marketplace_id,incident_id) DO UPDATE
                SET severity=EXCLUDED.severity, source=EXCLUDED.source, route=EXCLUDED.route, status=EXCLUDED.status,
                    summary=EXCLUDED.summary, evidence_refs=EXCLUDED.evidence_refs, missing_data=EXCLUDED.missing_data,
                    escalation_required=EXCLUDED.escalation_required
                RETURNING id,operation_id,account_id,marketplace_id,incident_id,severity,source,route,status,summary,evidence_refs,missing_data,escalation_required,observed_at,created_by,created_at""",
                (
                    row_id, operation_id, account_id, marketplace_id, incident["incident_id"], incident["severity"],
                    incident["source"], incident["route"], incident["status"], incident["summary"],
                    Jsonb(incident.get("evidence_refs", [])), Jsonb(incident.get("missing_data", [])),
                    bool(incident.get("escalation_required")), incident["observed_at"], created_by,
                ),
            ).fetchone()
            return self._response(row)

    def list_ops_incidents(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,incident_id,severity,source,route,status,summary,evidence_refs,missing_data,escalation_required,observed_at,created_by,created_at FROM {SCHEMA}.ops_incidents WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at DESC",
                (operation_id, account_id, marketplace_id),
            ).fetchall()
            return [self._response(row) for row in rows]

    def record_restore_gate(self, context: Any, *, backup_ref: str, backup_status: str, restore_status: str,
                            external_state_known: bool, gate: Mapping[str, Any], evaluated_by: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        row_id = uuid4()
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.ops_restore_gates(id,operation_id,account_id,marketplace_id,backup_ref,backup_status,restore_status,external_state_known,audit_preserved,gate_status,blockers,evaluated_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id,operation_id,account_id,marketplace_id,backup_ref,backup_status,restore_status,external_state_known,audit_preserved,gate_status,blockers,evaluated_by,created_at""",
                (
                    row_id, operation_id, account_id, marketplace_id, backup_ref, backup_status, restore_status,
                    external_state_known, bool(gate.get("audit_preserved")), gate["status"],
                    Jsonb(gate.get("blockers", [])), evaluated_by,
                ),
            ).fetchone()
            return self._response(row)

    def list_restore_gates(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,backup_ref,backup_status,restore_status,external_state_known,audit_preserved,gate_status,blockers,evaluated_by,created_at FROM {SCHEMA}.ops_restore_gates WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at DESC",
                (operation_id, account_id, marketplace_id),
            ).fetchall()
            return [self._response(row) for row in rows]

    def sweep_retention(self, context: Any, *, dry_run: bool = True) -> dict[str, Any]:
        """Count or redact expired export payloads without deleting audit history or active evidence."""
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            expired = cur.execute(
                f"SELECT count(*) AS cnt FROM {SCHEMA}.export_jobs WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND expires_at IS NOT NULL AND expires_at < now()",
                (operation_id, account_id, marketplace_id),
            ).fetchone()
            expired_count = int(expired["cnt"] if expired else 0)
            purged = 0
            if not dry_run and expired_count > 0:
                res = cur.execute(
                    f"DELETE FROM {SCHEMA}.export_jobs WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND expires_at IS NOT NULL AND expires_at < now()",
                    (operation_id, account_id, marketplace_id),
                )
                purged = res.rowcount or 0
            return {
                "dry_run": dry_run,
                "expired_exports_found": expired_count,
                "expired_exports_removed": purged,
                "audit_events_preserved": True,
                "active_evidences_preserved": True,
            }

    # --- Pontos 4, 5, 6: Conceptual Domain Normalization & Persistent Orchestrator ---
    def _sync_catalog_offer_in_cur(self, cur: Any, *, operation_id: str, account_id: str, marketplace_id: str,
                                   product_id: UUID | str, name: str, asin: str | None, sku: str | None,
                                   currency: str, attributes: Mapping[str, Any], observed: Mapping[str, Any]) -> None:
        cur.execute(
            f"INSERT INTO {SCHEMA}.operations(id,name) VALUES (%s,%s) ON CONFLICT (id) DO NOTHING",
            (operation_id, operation_id),
        )
        cur.execute(
            f"INSERT INTO {SCHEMA}.accounts(id,operation_id,display_name,seller_id) VALUES (%s,%s,%s,%s) ON CONFLICT (operation_id,id) DO NOTHING",
            (account_id, operation_id, account_id, account_id),
        )
        catalog_item_id: UUID | None = None
        clean_asin = str(asin).strip() if asin else ""
        if clean_asin:
            catalog_item_id = uuid4()
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.catalog_items(id,operation_id,account_id,marketplace_id,asin,title,observed_snapshot,observed_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,CASE WHEN %s THEN now() ELSE NULL END)
                ON CONFLICT (operation_id,account_id,marketplace_id,asin) DO UPDATE
                SET title=COALESCE(EXCLUDED.title,custom_amazonrobot.catalog_items.title),
                    observed_snapshot=CASE WHEN EXCLUDED.observed_snapshot <> '{{}}'::jsonb THEN EXCLUDED.observed_snapshot ELSE custom_amazonrobot.catalog_items.observed_snapshot END,
                    observed_at=COALESCE(EXCLUDED.observed_at,custom_amazonrobot.catalog_items.observed_at),
                    updated_at=now()
                RETURNING id""",
                (catalog_item_id, operation_id, account_id, marketplace_id, clean_asin, name, Jsonb(observed), bool(observed)),
            ).fetchone()
            if row:
                catalog_item_id = row["id"]
        clean_sku = str(sku).strip() if sku else ""
        if clean_sku:
            cur.execute(
                f"""INSERT INTO {SCHEMA}.seller_offers(id,operation_id,account_id,marketplace_id,product_id,catalog_item_id,sku,asin,state,currency,metadata)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (operation_id,account_id,marketplace_id,sku) DO UPDATE
                SET catalog_item_id=COALESCE(EXCLUDED.catalog_item_id,custom_amazonrobot.seller_offers.catalog_item_id),
                    asin=COALESCE(EXCLUDED.asin,custom_amazonrobot.seller_offers.asin),
                    state=EXCLUDED.state,
                    updated_at=now()""",
                (uuid4(), operation_id, account_id, marketplace_id, UUID(str(product_id)), catalog_item_id,
                 clean_sku, clean_asin or None, "observed" if observed else "declared", currency if len(currency) == 3 else "USD",
                 Jsonb({"attributes": dict(attributes)})),
            )
            if observed:
                cur.execute(
                    f"""INSERT INTO {SCHEMA}.listing_versions(id,operation_id,account_id,marketplace_id,product_id,sku,stage,revision,payload,created_by)
                    VALUES (%s,%s,%s,%s,%s,%s,'observed',1,%s,'sp_api_sync')""",
                    (uuid4(), operation_id, account_id, marketplace_id, UUID(str(product_id)), clean_sku, Jsonb(observed)),
                )
        for attr, val in attributes.items():
            cur.execute(
                f"""INSERT INTO {SCHEMA}.product_facts(id,operation_id,account_id,marketplace_id,product_id,attribute,value,origin,status,evidence_refs)
                VALUES (%s,%s,%s,%s,%s,%s,%s,'product_attributes','declared','[]'::jsonb)
                ON CONFLICT (operation_id,account_id,marketplace_id,product_id,attribute,origin) DO UPDATE
                SET value=EXCLUDED.value, updated_at=now()""",
                (uuid4(), operation_id, account_id, marketplace_id, UUID(str(product_id)), str(attr), Jsonb(val)),
            )

    def upsert_operation_context(self, context: Any, *, account_name: str, marketplace_name: str,
                                 currency: str, timezone_name: str, language: str = "en_US") -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        cur_code = currency.strip().upper() if len(currency.strip()) == 3 else "USD"
        with self._scoped(context) as cur:
            cur.execute(f"INSERT INTO {SCHEMA}.operations(id,name) VALUES (%s,%s) ON CONFLICT (id) DO NOTHING", (operation_id, operation_id))
            cur.execute(f"INSERT INTO {SCHEMA}.accounts(id,operation_id,display_name,seller_id) VALUES (%s,%s,%s,%s) ON CONFLICT (operation_id,id) DO UPDATE SET display_name=EXCLUDED.display_name,updated_at=now()", (account_id, operation_id, account_name, account_id))
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.operation_contexts(operation_id,account_id,marketplace_id,account_name,marketplace_name,currency,timezone,language,active)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,true)
                ON CONFLICT (operation_id,account_id,marketplace_id) DO UPDATE
                SET account_name=EXCLUDED.account_name, marketplace_name=EXCLUDED.marketplace_name,
                    currency=EXCLUDED.currency, timezone=EXCLUDED.timezone, language=EXCLUDED.language,
                    active=true, updated_at=now()
                RETURNING operation_id,account_id,marketplace_id,account_name,marketplace_name,currency,timezone,language,active,created_at,updated_at""",
                (operation_id, account_id, marketplace_id, account_name, marketplace_name, cur_code, timezone_name, language),
            ).fetchone()
            return self._response(row)

    def get_operation_context(self, context: Any) -> dict[str, Any] | None:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"SELECT operation_id,account_id,marketplace_id,account_name,marketplace_name,currency,timezone,language,active FROM {SCHEMA}.operation_contexts WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s",
                (operation_id, account_id, marketplace_id),
            ).fetchone()
            return self._response(row) if row else None

    def list_operation_contexts(self, context: Any, *, limit: int = 100) -> list[dict[str, Any]]:
        """Discover active contexts inside the authenticated operation.

        Migration 006 grants SELECT-only operation-level discovery; all
        mutations and normal domain reads remain exact account/marketplace
        scoped through the existing RLS policy.
        """
        operation_id, _account_id, _marketplace_id = _context_values(context)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise DomainError("context_limit_invalid", "Limite de contextos inválido.")
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT operation_id,account_id,marketplace_id,account_name,marketplace_name,currency,timezone,language,active "
                f"FROM {SCHEMA}.operation_contexts WHERE operation_id=%s AND active=true "
                f"ORDER BY account_name,marketplace_name,account_id,marketplace_id LIMIT %s",
                (operation_id, limit),
            ).fetchall()
            return [self._response(row) for row in rows]

    def upsert_connection(self, context: Any, *, provider: str, read_mode: str, write_mode: str,
                          status: str, secret_ref: str | None = None, metadata: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        clean_meta = Redactor.value(dict(metadata or {}))
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.connections(id,operation_id,account_id,marketplace_id,provider,read_mode,write_mode,secret_ref,status,metadata,verified_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now())
                ON CONFLICT (operation_id,account_id,marketplace_id,provider) DO UPDATE
                SET read_mode=EXCLUDED.read_mode, write_mode=EXCLUDED.write_mode, secret_ref=COALESCE(EXCLUDED.secret_ref,custom_amazonrobot.connections.secret_ref),
                    status=EXCLUDED.status, metadata=EXCLUDED.metadata, verified_at=now(), updated_at=now()
                RETURNING id,operation_id,account_id,marketplace_id,provider,read_mode,write_mode,secret_ref,status,metadata,verified_at,created_at,updated_at""",
                (uuid4(), operation_id, account_id, marketplace_id, provider, read_mode, write_mode, secret_ref, status, Jsonb(clean_meta)),
            ).fetchone()
            return self._response(row)

    def list_connections(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,provider,read_mode,write_mode,secret_ref,status,metadata,verified_at,created_at,updated_at FROM {SCHEMA}.connections WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY provider",
                (operation_id, account_id, marketplace_id),
            ).fetchall()
            return [self._response(row) for row in rows]

    def record_listing_version(self, context: Any, *, product_id: UUID | str | None, sku: str, stage: str,
                               revision: int = 1, base_version: str | None = None, payload: Mapping[str, Any] | None = None,
                               diff: Mapping[str, Any] | None = None, proposal_id: UUID | str | None = None,
                               approval_id: UUID | str | None = None, publication_attempt_id: UUID | str | None = None,
                               created_by: str = "system") -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.listing_versions(id,operation_id,account_id,marketplace_id,product_id,sku,stage,revision,base_version,payload,diff,proposal_id,approval_id,publication_attempt_id,created_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id,operation_id,account_id,marketplace_id,product_id,sku,stage,revision,base_version,payload,diff,proposal_id,approval_id,publication_attempt_id,created_by,created_at""",
                (uuid4(), operation_id, account_id, marketplace_id, UUID(str(product_id)) if product_id else None, sku,
                 stage, revision, base_version, Jsonb(payload or {}), Jsonb(diff or {}),
                 UUID(str(proposal_id)) if proposal_id else None, UUID(str(approval_id)) if approval_id else None,
                 UUID(str(publication_attempt_id)) if publication_attempt_id else None, created_by),
            ).fetchone()
            return self._response(row)

    def list_listing_versions(self, context: Any, *, product_id: UUID | str | None = None, sku: str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s"
            params: list[Any] = [operation_id, account_id, marketplace_id]
            if product_id:
                where += " AND product_id=%s"
                params.append(UUID(str(product_id)))
            if sku:
                where += " AND sku=%s"
                params.append(sku)
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,product_id,sku,stage,revision,base_version,payload,diff,proposal_id,approval_id,publication_attempt_id,created_by,created_at FROM {SCHEMA}.listing_versions WHERE {where} ORDER BY created_at DESC",
                params,
            ).fetchall()
            return [self._response(row) for row in rows]

    def add_asset(self, context: Any, *, product_id: UUID | str | None, asset_type: str, stage: str,
                  url_or_ref: str, evidence_id: UUID | str | None = None, metadata: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.assets(id,operation_id,account_id,marketplace_id,product_id,asset_type,stage,url_or_ref,evidence_id,metadata)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id,operation_id,account_id,marketplace_id,product_id,asset_type,stage,url_or_ref,evidence_id,metadata,created_at""",
                (uuid4(), operation_id, account_id, marketplace_id, UUID(str(product_id)) if product_id else None,
                 asset_type, stage, url_or_ref, UUID(str(evidence_id)) if evidence_id else None, Jsonb(metadata or {})),
            ).fetchone()
            return self._response(row)

    def list_assets(self, context: Any, *, product_id: UUID | str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s"
            params: list[Any] = [operation_id, account_id, marketplace_id]
            if product_id:
                where += " AND product_id=%s"
                params.append(UUID(str(product_id)))
            rows = cur.execute(
                f"SELECT id,operation_id,account_id,marketplace_id,product_id,asset_type,stage,url_or_ref,evidence_id,metadata,created_at FROM {SCHEMA}.assets WHERE {where} ORDER BY created_at DESC",
                params,
            ).fetchall()
            return [self._response(row) for row in rows]

    def list_catalog_and_offers(self, context: Any) -> dict[str, list[dict[str, Any]]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            items = [self._response(r) for r in cur.execute(f"SELECT id,asin,title,brand,product_type,category,observed_at FROM {SCHEMA}.catalog_items WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at", (operation_id, account_id, marketplace_id)).fetchall()]
            offers = [self._response(r) for r in cur.execute(f"SELECT id,product_id,catalog_item_id,sku,asin,fulfillment_channel,state,price,currency,quantity FROM {SCHEMA}.seller_offers WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at", (operation_id, account_id, marketplace_id)).fetchall()]
            return {"catalog_items": items, "seller_offers": offers}

    def upsert_hypothesis(self, context: Any, *, hypothesis_id: UUID | str | None = None, case_id: UUID | str | None = None,
                          product_id: UUID | str | None = None, statement: str, classification: str,
                          explanation: str | None = None, evidence_refs: list[str] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        row_id = UUID(str(hypothesis_id)) if hypothesis_id else uuid4()
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.hypotheses(id,operation_id,account_id,marketplace_id,case_id,product_id,statement,classification,explanation,evidence_refs)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE
                SET classification=EXCLUDED.classification, explanation=EXCLUDED.explanation, evidence_refs=EXCLUDED.evidence_refs,
                    version=custom_amazonrobot.hypotheses.version+1, updated_at=now()
                RETURNING id,operation_id,account_id,marketplace_id,case_id,product_id,statement,classification,explanation,evidence_refs,version,created_at,updated_at""",
                (row_id, operation_id, account_id, marketplace_id, UUID(str(case_id)) if case_id else None,
                 UUID(str(product_id)) if product_id else None, statement, classification, explanation, Jsonb(list(evidence_refs or []))),
            ).fetchone()
            return self._response(row)

    def list_hypotheses(self, context: Any, *, case_id: UUID | str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s"
            params: list[Any] = [operation_id, account_id, marketplace_id]
            if case_id:
                where += " AND case_id=%s"
                params.append(UUID(str(case_id)))
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,case_id,product_id,statement,classification,explanation,evidence_refs,version,created_at,updated_at FROM {SCHEMA}.hypotheses WHERE {where} ORDER BY created_at DESC", params).fetchall()
            return [self._response(row) for row in rows]

    def record_verification(self, context: Any, *, case_id: UUID | str | None, target_type: str, target_id: str,
                            outcome: str, observed_before: Mapping[str, Any], observed_after: Mapping[str, Any],
                            evidence_refs: list[str], verified_by: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.verification_records(id,operation_id,account_id,marketplace_id,case_id,target_type,target_id,outcome,observed_before,observed_after,evidence_refs,verified_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id,operation_id,account_id,marketplace_id,case_id,target_type,target_id,outcome,observed_before,observed_after,evidence_refs,verified_by,verified_at""",
                (uuid4(), operation_id, account_id, marketplace_id, UUID(str(case_id)) if case_id else None,
                 target_type, target_id, outcome, Jsonb(observed_before), Jsonb(observed_after), Jsonb(list(evidence_refs)), verified_by),
            ).fetchone()
            return self._response(row)

    def record_cost_model(self, context: Any, *, product_id: UUID | str, sku: str | None, currency: str,
                          cogs: Decimal | None, fba_fee: Decimal | None, referral_pct: Decimal | None,
                          shipping: Decimal | None, other_costs: Decimal | None, net_margin: Decimal | None,
                          payload: Mapping[str, Any]) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            prev = cur.execute(f"SELECT COALESCE(MAX(revision),0) AS r FROM {SCHEMA}.cost_models WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s AND product_id=%s", (operation_id, account_id, marketplace_id, UUID(str(product_id)))).fetchone()
            rev = int(prev["r"] if prev else 0) + 1
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.cost_models(id,operation_id,account_id,marketplace_id,product_id,sku,revision,currency,cogs,fba_fee,referral_pct,shipping,other_costs,net_margin,payload)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id,operation_id,account_id,marketplace_id,product_id,sku,revision,currency,cogs,fba_fee,referral_pct,shipping,other_costs,net_margin,payload,created_at""",
                (uuid4(), operation_id, account_id, marketplace_id, UUID(str(product_id)), sku, rev, currency if len(currency) == 3 else "USD",
                 cogs, fba_fee, referral_pct, shipping, other_costs, net_margin, Jsonb(payload)),
            ).fetchone()
            return self._response(row)

    def upsert_campaign(self, context: Any, *, campaign_id: UUID | str | None = None, external_campaign_id: str | None = None,
                        product_id: UUID | str | None = None, name: str, channel: str = "sponsored_products",
                        status: str = "draft", daily_budget: Decimal | None = None, currency: str = "USD",
                        metadata: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        cid = UUID(str(campaign_id)) if campaign_id else uuid4()
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.campaigns(id,operation_id,account_id,marketplace_id,external_campaign_id,product_id,name,channel,status,daily_budget,currency,metadata)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE
                SET status=EXCLUDED.status, daily_budget=EXCLUDED.daily_budget, metadata=EXCLUDED.metadata, updated_at=now()
                RETURNING id,operation_id,account_id,marketplace_id,external_campaign_id,product_id,name,channel,status,daily_budget,currency,metadata,created_at,updated_at""",
                (cid, operation_id, account_id, marketplace_id, external_campaign_id, UUID(str(product_id)) if product_id else None,
                 name, channel, status, daily_budget, currency if len(currency) == 3 else "USD", Jsonb(metadata or {})),
            ).fetchone()
            return self._response(row)

    def list_campaigns(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,external_campaign_id,product_id,name,channel,status,daily_budget,currency,metadata,created_at,updated_at FROM {SCHEMA}.campaigns WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at DESC", (operation_id, account_id, marketplace_id)).fetchall()
            return [self._response(row) for row in rows]

    def upsert_experiment(self, context: Any, *, experiment_id: UUID | str | None = None, product_id: UUID | str | None = None,
                          hypothesis: str, design: str, primary_metric: str, status: str = "draft",
                          guardrails: list[Any] | None = None, decision_rules: list[Any] | None = None,
                          evaluation: Mapping[str, Any] | None = None, decision: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        eid = UUID(str(experiment_id)) if experiment_id else uuid4()
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.experiments(id,operation_id,account_id,marketplace_id,product_id,hypothesis,design,primary_metric,status,guardrails,decision_rules,evaluation,decision)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE
                SET status=EXCLUDED.status, guardrails=EXCLUDED.guardrails, decision_rules=EXCLUDED.decision_rules,
                    evaluation=COALESCE(EXCLUDED.evaluation,custom_amazonrobot.experiments.evaluation),
                    decision=COALESCE(EXCLUDED.decision,custom_amazonrobot.experiments.decision),
                    version=custom_amazonrobot.experiments.version+1, updated_at=now()
                RETURNING id,operation_id,account_id,marketplace_id,product_id,hypothesis,design,primary_metric,status,guardrails,decision_rules,evaluation,decision,version,created_at,updated_at""",
                (eid, operation_id, account_id, marketplace_id, UUID(str(product_id)) if product_id else None,
                 hypothesis, design, primary_metric, status, Jsonb(list(guardrails or [])), Jsonb(list(decision_rules or [])),
                 Jsonb(evaluation) if evaluation is not None else None, Jsonb(decision) if decision is not None else None),
            ).fetchone()
            return self._response(row)

    def list_experiments(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,product_id,hypothesis,design,primary_metric,status,guardrails,decision_rules,evaluation,decision,version,created_at,updated_at FROM {SCHEMA}.experiments WHERE operation_id=%s AND account_id=%s AND marketplace_id=%s ORDER BY created_at DESC", (operation_id, account_id, marketplace_id)).fetchall()
            return [self._response(row) for row in rows]

    def record_metric_series(self, context: Any, *, product_id: UUID | str | None = None, sku: str | None = None,
                             metric_name: str, period_start: str, period_end: str, value: Decimal | None,
                             currency: str | None = None, coverage: str = "observed",
                             evidence_id: UUID | str | None = None, metadata: Mapping[str, Any] | None = None) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            row = cur.execute(
                f"""INSERT INTO {SCHEMA}.metric_series(id,operation_id,account_id,marketplace_id,product_id,sku,metric_name,period_start,period_end,value,currency,coverage,evidence_id,metadata)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id,operation_id,account_id,marketplace_id,product_id,sku,metric_name,period_start,period_end,value,currency,coverage,evidence_id,metadata,created_at""",
                (uuid4(), operation_id, account_id, marketplace_id, UUID(str(product_id)) if product_id else None, sku,
                 metric_name, period_start, period_end, value, currency, coverage, UUID(str(evidence_id)) if evidence_id else None, Jsonb(metadata or {})),
            ).fetchone()
            return self._response(row)

    def list_metric_series(self, context: Any, *, metric_name: str | None = None, start_date: str | None = None, end_date: str | None = None) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            where = "operation_id=%s AND account_id=%s AND marketplace_id=%s"
            params: list[Any] = [operation_id, account_id, marketplace_id]
            if metric_name:
                where += " AND metric_name=%s"
                params.append(metric_name)
            if start_date:
                where += " AND period_end >= %s"
                params.append(start_date)
            if end_date:
                where += " AND period_start <= %s"
                params.append(end_date)
            rows = cur.execute(f"SELECT id,operation_id,account_id,marketplace_id,product_id,sku,metric_name,period_start,period_end,value,currency,coverage,evidence_id,metadata,created_at FROM {SCHEMA}.metric_series WHERE {where} ORDER BY period_start ASC,created_at ASC", params).fetchall()
            return [self._response(row) for row in rows]

    def save_orchestrator_session_plan(self, context: Any, *, command_id: str, objective: str, intent: str,
                                       status: str, response: Mapping[str, Any], tasks: list[Any],
                                       conflicts: list[Any], created_by: str) -> dict[str, Any]:
        operation_id, account_id, marketplace_id = _context_values(context)
        session_id = uuid4()
        plan_id = uuid4()
        with self._scoped(context) as cur:
            sess = cur.execute(
                f"""INSERT INTO {SCHEMA}.orchestrator_sessions(id,operation_id,account_id,marketplace_id,command_id,objective,intent,status,response,created_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (operation_id,command_id) DO UPDATE
                SET status=EXCLUDED.status, response=EXCLUDED.response, updated_at=now()
                RETURNING id,operation_id,account_id,marketplace_id,command_id,objective,intent,status,response,created_by,created_at,updated_at""",
                (session_id, operation_id, account_id, marketplace_id, command_id, objective, intent, status, Jsonb(dict(response)), created_by),
            ).fetchone()
            assert sess is not None
            plan = cur.execute(
                f"""INSERT INTO {SCHEMA}.orchestrator_plans(id,session_id,operation_id,account_id,marketplace_id,tasks,conflicts,status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id,session_id,tasks,conflicts,status,created_at""",
                (plan_id, sess["id"], operation_id, account_id, marketplace_id, Jsonb(tasks), Jsonb(conflicts), "planned" if tasks else "advisory"),
            ).fetchone()
            return {"session": self._response(sess), "plan": self._response(plan) if plan else None}

    def list_orchestrator_sessions(self, context: Any) -> list[dict[str, Any]]:
        operation_id, account_id, marketplace_id = _context_values(context)
        with self._scoped(context) as cur:
            rows = cur.execute(
                f"""SELECT s.id,s.command_id,s.objective,s.intent,s.status,s.response,s.created_by,s.created_at,
                           (SELECT jsonb_agg(jsonb_build_object('id',p.id,'tasks',p.tasks,'conflicts',p.conflicts,'status',p.status))
                            FROM {SCHEMA}.orchestrator_plans p WHERE p.session_id=s.id) AS plans
                    FROM {SCHEMA}.orchestrator_sessions s
                    WHERE s.operation_id=%s AND s.account_id=%s AND s.marketplace_id=%s
                    ORDER BY s.created_at DESC LIMIT 50""",
                (operation_id, account_id, marketplace_id),
            ).fetchall()
            return [self._response(row) for row in rows]


def _cli() -> int:
    parser = argparse.ArgumentParser(description="Team Amazon persistence utilities")
    parser.add_argument("command", choices=("migrate", "health"))
    args = parser.parse_args()
    _load_dotenv()
    with PostgresPersistence.from_env() as persistence:
        if args.command == "migrate":
            applied = persistence.migrate()
            print(json.dumps({"status": "migrated", "versions": applied}))
        else:
            print(json.dumps({"status": "ok" if persistence.health() else "failed"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())

