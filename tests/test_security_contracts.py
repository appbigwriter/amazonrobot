from decimal import Decimal

import pytest

from team_amazon.security import (
    AuditEvent,
    AuditLog,
    HealthStatus,
    Redactor,
    SecurityContractError,
    UsageEvent,
    UsageLedger,
)


def usage(**overrides):
    values = {
        "task_id": "task-1",
        "agent_id": "agent-1",
        "units": "10",
        "currency": "USD",
        "cost": "0.20",
        "cost_status": "estimated",
        "period": "2026-12-09",
    }
    values.update(overrides)
    return UsageEvent(**values)


def test_audit_metadata_is_redacted_recursively():
    event = AuditLog().record(AuditEvent(
        "actor", "read", "case", "case-1", "allowed", "corr",
        metadata={"nested": [{"token": "secret-value"}], "safe": "secret=also-hidden"},
    ))
    assert event.metadata["nested"][0]["token"] == "[REDACTED]"
    assert "secret-value" not in repr(event.metadata)
    assert "also-hidden" not in repr(event.metadata)
    assert Redactor.text("Authorization: Bearer abc123") == "[REDACTED]"


def test_usage_ledger_tracks_estimated_cost_and_blocks_independent_limit():
    ledger = UsageLedger(max_cost="0.30", currency="USD")
    ledger.record(usage(cost="0.20"))
    assert ledger.total_cost() == Decimal("0.20")
    with pytest.raises(SecurityContractError, match="cost_limit_reached"):
        ledger.record(usage(cost="0.11"))


def test_usage_unknown_cost_is_explicit_and_mixed_currency_not_aggregated():
    event = usage(cost=None, cost_status="unknown")
    ledger = UsageLedger()
    ledger.record(event)
    assert ledger.total_cost() is None
    ledger.record(usage(task_id="task-1b", currency="USD", cost="0.20", cost_status="known"))
    ledger.record(usage(task_id="task-2", currency="BRL", cost="1", cost_status="known"))
    with pytest.raises(SecurityContractError, match="incompatible_currency"):
        ledger.total_cost()


@pytest.mark.parametrize("kwargs", [
    {"units": True}, {"cost": "NaN"}, {"cost": None, "cost_status": "known"},
    {"cost": "1", "cost_status": "unknown"}, {"currency": "usd"},
])
def test_usage_contract_rejects_ambiguous_values(kwargs):
    with pytest.raises(SecurityContractError):
        usage(**kwargs)


def test_health_status_preserves_unknown_and_separates_components():
    assert HealthStatus().overall == "unknown"
    assert HealthStatus(application="healthy", queue="healthy", storage="healthy", connectors={"amazon": "unknown"}).overall == "unknown"
    status = HealthStatus(application="healthy", queue="healthy", storage="healthy", connectors={"amazon": "healthy"})
    assert status.overall == "healthy"
    assert status.as_dict()["connectors"] == {"amazon": "healthy"}
    with pytest.raises(SecurityContractError, match="health_status_invalid"):
        HealthStatus(application="healthy", queue="not-a-state")
