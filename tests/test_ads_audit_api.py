from __future__ import annotations

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {"operation_id": "ads-audit-op", "account_id": "ads-audit-account", "marketplace_id": "ads-audit-market"}


class AuditBackend:
    def __init__(self):
        self.events = []

    def append_audit(self, _context, **kwargs):
        self.events.append(kwargs)


class AdsAuditPlatform(WorkerPlatform):
    def __init__(self, backend):
        super().__init__(backend)
        self.monitor_kwargs = []

    def prepare_limited_test(self, _context, product_id, **kwargs):
        return {"status": "eligible_for_review", "test_id": kwargs["test_id"],
                "evidence_id": "evidence-prepare", "external_mutation": "not_executed"}

    def monitor_limited_test(self, _context, **kwargs):
        self.monitor_kwargs.append(kwargs)
        return {"test_id": kwargs["test_id"], "adjustment": {"status": "blocked"},
                "stop_evaluation": {"status": "triggered"}, "evidence_id": "evidence-monitor",
                "budget_source": "persisted_envelope",
                "budget_envelope": {"envelope_ref": "ads-daily"}, "external_mutation": False}

    def evaluate_limited_test(self, _context, **kwargs):
        self.evaluate_kwargs = kwargs
        return {"status": "ready", "test_id": kwargs["test_id"],
                "evidence_id": "evidence-evaluate", "external_mutation": False}


def test_ads_limited_phase_audits_are_contextual_and_payload_minimal(monkeypatch):
    monkeypatch.setenv("AUTHORITY_OPERATOR_TOKEN", "ads-audit-token")
    monkeypatch.setenv("AUTHORITY_OPERATOR_OPERATIONS", SCOPE["operation_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_ACCOUNTS", SCOPE["account_id"])
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", SCOPE["marketplace_id"])
    backend = AuditBackend()
    platform = AdsAuditPlatform(backend)
    client = TestClient(create_app(platform))
    headers = {"Authorization": "Bearer ads-audit-token"}

    prepared = client.post("/api/ads/limited-tests", headers=headers, json={
        "context": SCOPE, "product_id": "product-1", "test_id": "test-1", "region": "BR-SP",
        "objective": "validate demand", "targeting": [{"type": "keyword", "value": "demo"}],
        "budget": {"amount": "50", "currency": "USD"}, "duration": "7d",
        "stop_rules": ["acos_gt_40"],
    })
    assert prepared.status_code == 201, prepared.text

    monitored = client.post("/api/ads/limited-tests/test-1/monitor", headers=headers, json={
        "context": SCOPE, "test_id": "test-1", "currency": "USD", "limit": "50", "reserved": "10",
        "tolerance_seconds": 300, "policy_revision": "policy-v1", "current_policy_revision": "policy-v1",
        "increase": "0", "metrics": {},
        "idempotency_key": "ads-monitor-once",
    })
    assert monitored.status_code == 200, monitored.text
    assert platform.monitor_kwargs[0]["idempotency_key"] == "ads-monitor-once"

    evaluated = client.post("/api/ads/limited-tests/test-1/evaluate", headers=headers, json={
        "context": SCOPE, "test_id": "test-1", "version": "v1", "design": "observational",
        "minimum_samples": 10, "sample_count": 10, "evidence_refs": ["evidence-1"],
        "baseline_evidence_ref": "baseline-evidence-1",
        "cost_evidence_refs": ["cost-evidence-1"],
        "decision_rules": [{"metric": "orders", "operator": ">", "threshold": 0}],
        "idempotency_key": "ads-evaluation-once",
    })
    assert evaluated.status_code == 200, evaluated.text
    assert platform.evaluate_kwargs["idempotency_key"] == "ads-evaluation-once"
    actions = {event["action"] for event in backend.events}
    assert {"ads:limited-test-prepare", "ads:limited-test-monitor", "ads:limited-test-evaluate"}.issubset(actions)
    assert all("budget" not in event.get("metadata", {}) and "metrics" not in event.get("metadata", {})
               for event in backend.events)
    monitor_audit = next(event for event in backend.events if event["action"] == "ads:limited-test-monitor")
    assert monitor_audit["metadata"]["budget_source"] == "persisted_envelope"
    assert monitor_audit["metadata"]["budget_envelope_ref"] == "ads-daily"

