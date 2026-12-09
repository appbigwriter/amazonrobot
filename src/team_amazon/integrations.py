"""Importação idempotente e retomável, sem credenciais reais (SPEC-03)."""

from dataclasses import dataclass, field

from .contracts import DomainError


@dataclass
class ImportBatch:
    id: str
    context: dict
    provenance: str
    accepted: list[dict] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    cursor: str | None = None
    status: str = "preview"


class ImportService:
    def __init__(self) -> None:
        self.batches: dict[str, ImportBatch] = {}
        self.source_keys: set[tuple[str, str]] = set()

    def preview(self, batch_id: str, rows: list[dict], context: dict, provenance: str) -> ImportBatch:
        if not context.get("operation_id") or not context.get("account_id") or not context.get("period"):
            raise DomainError("context_required", "Operação, conta e período são obrigatórios.")
        batch = ImportBatch(batch_id, dict(context), provenance)
        seen: set[str] = set()
        for index, row in enumerate(rows):
            source_id = str(row.get("id", ""))
            key = (provenance, source_id)
            if not source_id or key in self.source_keys or source_id in seen:
                batch.rejected.append({"row": index, "reason": "duplicate_or_missing_id"})
            else:
                seen.add(source_id)
                batch.accepted.append(dict(row))
        self.batches[batch_id] = batch
        return batch

    def commit(self, batch_id: str) -> ImportBatch:
        batch = self.batches[batch_id]
        for row in batch.accepted:
            self.source_keys.add((batch.provenance, str(row["id"])))
        batch.status = "committed"
        return batch

    def resume(self, batch_id: str, cursor: str, rows: list[dict]) -> ImportBatch:
        batch = self.batches[batch_id]
        batch.cursor = cursor
        for row in rows:
            key = (batch.provenance, str(row.get("id", "")))
            if key not in self.source_keys:
                batch.accepted.append(dict(row))
        return batch

    def mark_partial(self, batch_id: str, warning: str = "external_limit") -> ImportBatch:
        """Retém dados já comprometidos e torna a incompletude explícita."""
        batch = self.batches[batch_id]
        batch.status = "partial"
        batch.rejected.append({"reason": warning, "preserve_previous": True})
        return batch

