"""Checkpointed, resumable page synchronization without external writes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from .contracts import DomainError


@dataclass(frozen=True)
class SyncResult:
    status: str
    items_seen: int
    pages: int
    warnings: tuple[str, ...] = ()
    last_error_code: str | None = None


class CheckpointSync:
    """Coordinate fetch -> persist -> checkpoint ordering for a provider."""

    def __init__(self, repository: Any):
        self.repository = repository

    def _save_checkpoint(self, context: Any, provider: str, **payload: Any) -> None:
        """Persist when supported; keep lightweight test adapters usable."""
        saver = getattr(self.repository, "save_checkpoint", None)
        if callable(saver):
            saver(context, provider, **payload)

    def run(self, context: Any, provider: str, *, fetch_page: Callable[[str | None], Mapping[str, Any]], persist_page: Callable[[list[Mapping[str, Any]]], None], max_pages: int = 100) -> SyncResult:
        if not provider.strip():
            raise DomainError("provider_required", "Provider é obrigatório.")
        if max_pages < 1:
            raise DomainError("invalid_page_limit", "max_pages deve ser positivo.")
        checkpoint = self.repository.get_checkpoint(context, provider)
        token = checkpoint.get("next_token") if checkpoint and checkpoint.get("status") in {"partial", "failed"} else None
        items_seen = int(checkpoint.get("items_seen", 0)) if checkpoint else 0
        pages = 0
        warnings: list[str] = []
        try:
            while pages < max_pages:
                page = fetch_page(token)
                if page.get("status") == "waiting_data":
                    code = str(page.get("reason") or "waiting_data")
                    self._save_checkpoint(context, provider, next_token=token, status="partial",
                                          items_seen=items_seen, last_error_code=code)
                    return SyncResult("waiting_data", items_seen, pages, tuple(warnings), code)
                if page.get("blocked"):
                    blocked = page.get("blocked") if isinstance(page.get("blocked"), Mapping) else {}
                    code = str(blocked.get("status") or "provider_blocked")
                    raise DomainError(code, str(blocked.get("reason") or "Provider bloqueado."))
                items = page.get("items", ())
                if not isinstance(items, (list, tuple)):
                    raise DomainError("invalid_page", "Página do provider deve conter lista de itens.")
                unique: list[Mapping[str, Any]] = []
                seen_skus: set[str] = set()
                for item in items:
                    if not isinstance(item, Mapping):
                        raise DomainError("invalid_item", "Item de página deve ser objeto.")
                    sku = str(item.get("sku", "")).strip()
                    if not sku:
                        raise DomainError("sku_required", "Item de sincronização exige SKU.")
                    if sku in seen_skus:
                        warnings.append(f"duplicate_sku:{sku}")
                        continue
                    seen_skus.add(sku)
                    unique.append(item)
                # No checkpoint advances until the caller confirms persistence.
                persist_page(unique)
                pages += 1
                items_seen += len(unique)
                next_token = page.get("next_token")
                if next_token:
                    token = str(next_token)
                    self._save_checkpoint(context, provider, next_token=token, status="partial", items_seen=items_seen)
                    continue
                self._save_checkpoint(context, provider, next_token=None, status="completed", items_seen=items_seen)
                return SyncResult("completed", items_seen, pages, tuple(warnings))
            raise DomainError("page_limit", "Sincronização excedeu o limite de páginas.")
        except Exception as exc:
            code = getattr(exc, "code", "sync_failed")
            # Preserve the last successfully checkpointed cursor on failure.
            self._save_checkpoint(context, provider, next_token=token, status="failed", items_seen=items_seen, last_error_code=code)
            if isinstance(exc, DomainError):
                raise
            raise DomainError("sync_failed", "Sincronização falhou após preservar checkpoint.") from exc


__all__ = ["CheckpointSync", "SyncResult"]

