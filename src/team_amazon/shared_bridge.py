"""Ponte explícita para os contratos compartilhados existentes em ``app``.

O runtime mantém entidades ricas próprias; mensagens entre runtime, agentes e
UI usam somente os contratos serializáveis de ``app.contracts``.
"""

from typing import Any, Mapping

from app.contracts import ContextScope, EvidenceRef, Finding, Limits


def context_scope(context: Mapping[str, Any]) -> ContextScope:
    return ContextScope(
        account_id=str(context["account_id"]),
        marketplace_id=str(context["marketplace_id"]),
        operation_id=context.get("operation_id"),
        product_ids=tuple(context.get("product_ids", ())),
    )


def finding(text: str, *, code: str = "runtime", classification: str = "confirmed", evidence_refs: tuple[str, ...] = ()) -> Finding:
    return Finding(code=code, text=text, classification=classification, evidence_refs=evidence_refs)


__all__ = ["ContextScope", "EvidenceRef", "Finding", "Limits", "context_scope", "finding"]
