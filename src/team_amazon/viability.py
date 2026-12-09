"""S00: matriz de viabilidade e adapters seguros (SPEC-03)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class Capability:
    name: str
    source: str
    required_scopes: tuple[str, ...]
    mode: str = "assisted"
    validated: bool = False
    verification: str = "pending"
    notes: str = ""


class ViabilityMatrix:
    def __init__(self) -> None:
        self.capabilities: dict[str, Capability] = {}

    def record(self, capability: Capability) -> Capability:
        self.capabilities[capability.name] = capability
        return capability

    def pending(self) -> list[Capability]:
        return [c for c in self.capabilities.values() if not c.validated]

    def can_write(self, name: str) -> bool:
        c = self.capabilities.get(name)
        return bool(c and c.validated and c.mode == "connected")


class MockConnector:
    """Connector demonstrativo: nunca afirma acesso externo real."""

    def __init__(self, source: str = "mock") -> None:
        self.source = source
        self.connected = False
        self.last_checked: datetime | None = None
        self.scope: tuple[str, ...] = ()

    def test_connection(self, scopes: tuple[str, ...] = (), *, authorized: bool = False, write_scope: bool = False) -> dict:
        """Test only a caller-provided grant; no credential is accepted here."""
        self.connected = authorized
        self.scope = scopes
        self.last_checked = datetime.now(timezone.utc)
        return {
            "status": "simulated" if authorized else "not_authorized",
            "mode": "assisted",
            "source": self.source,
            "scope": scopes,
            "can_write": bool(authorized and write_scope and False),
            "last_checked": self.last_checked,
        }

    def import_report(self, rows: list[dict], context: dict, provenance: str) -> dict:
        if not context.get("operation_id") or not provenance:
            raise ValueError("context_and_provenance_required")
        accepted, rejected = [], []
        seen: set[str] = set()
        for i, row in enumerate(rows):
            key = str(row.get("id", i))
            if key in seen or not row:
                rejected.append({"row": i, "reason": "duplicate_or_empty"})
            else:
                seen.add(key)
                accepted.append(dict(row))
        return {"batch_id": f"mock-{len(seen)}", "accepted": accepted, "rejected": rejected, "completeness": "partial" if rejected else "complete", "provenance": provenance}

