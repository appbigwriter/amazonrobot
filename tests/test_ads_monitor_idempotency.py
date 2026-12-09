from types import SimpleNamespace

from team_amazon.api_service import WorkerPlatform


CONTEXT = SimpleNamespace(operation_id="ads-op", account_id="ads-account",
                          marketplace_id="ads-market", currency="BRL")


class EvidenceBackend:
    def __init__(self):
        self.items = [{
            "id": "prepared-1", "source_type": "operator:limited-test",
            "metadata": {"test_id": "test-1", "stop_rules": ["cost_above_50"], "status": "eligible_for_review"},
            "collected_at": "2026-12-09T12:00:00+00:00",
        }]
        self._next_id = 1

    def list_evidences(self, _context):
        return list(self.items)

    def create_evidence(self, _context, *, source_type, source_ref, checksum,
                        classification, observed_at, collected_at, metadata,
                        idempotency_key=None, **_kwargs):
        if idempotency_key:
            for item in self.items:
                if item.get("idempotency_key") == idempotency_key:
                    return {"id": item["id"]}
        item = {"id": f"monitor-{self._next_id}", "source_type": source_type,
                "source_ref": source_ref, "checksum": checksum,
                "classification": classification, "observed_at": observed_at.isoformat(),
                "collected_at": collected_at.isoformat(), "metadata": dict(metadata),
                "idempotency_key": idempotency_key}
        self._next_id += 1
        self.items.append(item)
        return {"id": item["id"]}


def test_ads_monitor_reuses_evidence_for_idempotency_key():
    backend = EvidenceBackend()
    platform = WorkerPlatform(backend)
    args = {
        "test_id": "test-1", "currency": "BRL", "observed_spend": "20",
        "observed_at": "2026-12-09T11:59:00Z", "limit": "100", "reserved": "10",
        "tolerance_seconds": 300, "policy_revision": "policy-v1",
        "current_policy_revision": "policy-v1", "increase": "0",
        "authorization_ref": None, "metrics": {}, "actor": "operator-1",
        "idempotency_key": "ads-monitor-once",
    }
    first = platform.monitor_limited_test(CONTEXT, **args)
    repeated = platform.monitor_limited_test(CONTEXT, **args)

    assert first["evidence_id"] == repeated["evidence_id"]
    assert len([item for item in backend.items if item.get("source_type") == "operator:ads-monitoring"]) == 1
