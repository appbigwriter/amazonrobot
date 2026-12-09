"""HTTP contract for the assisted Amazon Custom readiness flow."""

from __future__ import annotations

import os
from datetime import datetime

from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform


SCOPE = {"operation_id": "custom-api-op", "account_id": "custom-api-account", "marketplace_id": "custom-api-market"}


class MemoryBackend:
    """Small repository double exercising the same public WorkerPlatform seam."""

    def __init__(self) -> None:
        self.products = {"product-1": {"id": "product-1", "name": "Custom mug", "sku": "CUSTOM-1"}}
        self.evidences: list[dict] = [
            {"id": "costs-1", "operation_id": SCOPE["operation_id"], "account_id": SCOPE["account_id"],
             "marketplace_id": SCOPE["marketplace_id"], "source_type": "manual:costs", "checksum": "costs-checksum",
             "collected_at": "2026-12-09T09:00:00Z", "metadata": {}},
            {"id": "logistics-1", "operation_id": SCOPE["operation_id"], "account_id": SCOPE["account_id"],
             "marketplace_id": SCOPE["marketplace_id"], "source_type": "manual:logistics", "checksum": "logistics-checksum",
             "collected_at": "2026-12-09T09:01:00Z", "metadata": {}},
            {"id": "eligibility-1", "operation_id": SCOPE["operation_id"], "account_id": SCOPE["account_id"],
             "marketplace_id": SCOPE["marketplace_id"], "source_type": "manual:eligibility", "checksum": "eligibility-checksum",
             "collected_at": "2026-12-09T09:02:00Z", "metadata": {}},
        ]
        self.audit: list[dict] = []
        self.next_id = 3

    def get_product(self, context, product_id):
        product = self.products.get(product_id)
        if product and context.operation_id == SCOPE["operation_id"] and context.account_id == SCOPE["account_id"] and context.marketplace_id == SCOPE["marketplace_id"]:
            return product
        return None

    def list_evidences(self, context):
        if (context.operation_id, context.account_id, context.marketplace_id) != tuple(SCOPE.values()):
            return []
        return list(self.evidences)

    def create_evidence(self, context, *, source_type, source_ref, checksum, classification,
                        observed_at, collected_at, metadata=None, idempotency_key=None, evidence_id=None):
        for item in self.evidences:
            if item["checksum"] == checksum:
                return item
            if idempotency_key and item.get("idempotency_key") == idempotency_key:
                return item
        item = {"id": f"evidence-{self.next_id}", "operation_id": context.operation_id,
                "account_id": context.account_id, "marketplace_id": context.marketplace_id,
                "source_type": source_type, "source_ref": source_ref, "checksum": checksum,
                "classification": classification, "status": "active",
                "observed_at": observed_at.isoformat() if isinstance(observed_at, datetime) else str(observed_at),
                "collected_at": collected_at.isoformat() if isinstance(collected_at, datetime) else str(collected_at),
                "metadata": dict(metadata or {}), "version": 1, "idempotency_key": idempotency_key}
        self.next_id += 1
        self.evidences.append(item)
        return item

    def append_audit(self, context, **kwargs):
        self.audit.append(kwargs)


def _configure_authority() -> None:
    os.environ.update({
        "AUTHORITY_OPERATOR_TOKEN": "custom-operator-token",
        "AUTHORITY_OPERATOR_OPERATIONS": SCOPE["operation_id"],
        "AUTHORITY_OPERATOR_ACCOUNTS": SCOPE["account_id"],
        "AUTHORITY_OPERATOR_MARKETPLACES": SCOPE["marketplace_id"],
        "AUTHORITY_REVIEWER_TOKEN": "custom-reviewer-token",
        "AUTHORITY_REVIEWER_OPERATIONS": SCOPE["operation_id"],
        "AUTHORITY_REVIEWER_ACCOUNTS": SCOPE["account_id"],
        "AUTHORITY_REVIEWER_MARKETPLACES": SCOPE["marketplace_id"],
    })


def _proposal_body(**overrides):
    body = {
        "context": SCOPE,
        "proposal_id": "custom-proposal-1",
        "model_version": "custom-model-v1",
        "options": [
            {"id": "text", "kind": "text", "label": "Texto", "required": True,
             "constraints": {"max_length": 20}, "fabricable": True, "additional_cost": "2", "lead_time": "1d"},
            {"id": "color", "kind": "select", "label": "Cor", "required": True,
             "constraints": {"allowed_values": ["red", "blue"]}, "fabricable": True,
             "additional_cost": "0", "lead_time": "1d"},
        ],
        "pricing_rules": [{"ref": "custom-price-v1"}],
        "production_handoff": "internal-custom-review",
        "captured": {"text": "hello", "color": "red"},
        "production": {"text": "hello", "color": "red"},
        "costs_validated": True,
        "logistics_validated": True,
        "cost_evidence_refs": ["costs-1"],
        "logistics_evidence_refs": ["logistics-1"],
        "rule_version": "custom-rule-v1",
        "idempotency_key": "custom-proposal-request-1",
    }
    body.update(overrides)
    return body


def test_custom_readiness_proposal_approval_and_activation_are_scoped_and_fail_closed():
    _configure_authority()
    backend = MemoryBackend()
    client = TestClient(create_app(WorkerPlatform(backend)))
    operator = {"Authorization": "Bearer custom-operator-token"}
    reviewer = {"Authorization": "Bearer custom-reviewer-token"}

    readiness = client.post("/api/products/product-1/custom/readiness", headers=operator, json={
        "context": SCOPE, "personalization_need": True, "regional_availability": "available",
        "product_suitability": "suitable",
        "eligibility": {"status": "confirmed", "checked_at": "2026-12-09T10:00:00Z",
                         "valid_until": "2027-01-01", "evidence_refs": ["eligibility-1"], "rule_refs": ["rule-1"]},
    })
    assert readiness.status_code == 200, readiness.text
    assert readiness.json()["status"] == "eligible_for_review"
    assert readiness.json()["external_mutation"] == "not_executed"
    readiness_history = client.get("/api/products/product-1/custom/readiness/history",
                                   headers=operator, params=SCOPE)
    assert readiness_history.status_code == 200, readiness_history.text
    readiness_history_body = readiness_history.json()
    assert readiness_history_body["external_mutation"] == "not_executed"
    assert readiness_history_body["items"][0]["evidence_id"] == readiness.json()["evidence_id"]
    assert readiness_history_body["items"][0]["evidence_refs"] == ["eligibility-1"]
    assert any(item["action"] == "custom:readiness-history" for item in backend.audit)
    second_readiness = client.post("/api/products/product-1/custom/readiness", headers=operator, json={
        "context": SCOPE, "personalization_need": False, "regional_availability": "available",
        "product_suitability": "suitable", "eligibility": {"status": "pending"},
    })
    assert second_readiness.status_code == 200, second_readiness.text
    first_page = client.get("/api/products/product-1/custom/readiness/history",
                            headers=operator, params={**SCOPE, "limit": 1})
    assert first_page.status_code == 200, first_page.text
    assert len(first_page.json()["items"]) == 1
    assert first_page.json()["next_cursor"] is not None
    second_page = client.get("/api/products/product-1/custom/readiness/history", headers=operator,
                             params={**SCOPE, "limit": 1, "cursor": first_page.json()["next_cursor"]})
    assert second_page.status_code == 200, second_page.text
    assert len(second_page.json()["items"]) == 1
    assert second_page.json()["next_cursor"] is None
    invalid_history_limit = client.get("/api/products/product-1/custom/readiness/history",
                                       headers=operator, params={**SCOPE, "limit": 101})
    assert invalid_history_limit.status_code == 422
    foreign_history = client.get("/api/products/product-1/custom/readiness/history",
                                 headers=operator, params={**SCOPE, "account_id": "foreign-account"})
    assert foreign_history.status_code == 403
    missing_history = client.get("/api/products/other-product/custom/readiness/history",
                                 headers=operator, params=SCOPE)
    assert missing_history.status_code == 404
    foreign_readiness = client.post("/api/products/product-1/custom/readiness", headers=operator, json={
        "context": SCOPE, "personalization_need": True, "regional_availability": "available",
        "product_suitability": "suitable",
        "eligibility": {"status": "confirmed", "checked_at": "2026-12-09T10:00:00Z",
                         "valid_until": "2027-01-01", "evidence_refs": ["foreign-evidence"], "rule_refs": ["rule-1"]},
    })
    assert foreign_readiness.status_code == 403

    prepared = client.post("/api/products/product-1/custom/proposals", headers=operator,
                           json=_proposal_body())
    assert prepared.status_code == 201, prepared.text
    assert prepared.json()["status"] == "ready_for_review"
    assert prepared.json()["revision"] == 1
    assert any(item["action"] == "custom:proposal-prepare" for item in backend.audit)
    repeated = client.post("/api/products/product-1/custom/proposals", headers=operator,
                           json=_proposal_body())
    assert repeated.status_code == 201, repeated.text
    assert repeated.json()["evidence_id"] == prepared.json()["evidence_id"]

    revised = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/revision",
                          headers=operator, json={"context": SCOPE, "expected_revision": 1,
                          "production_spec": {"text": "updated", "color": "blue"},
                          "rule_version": "custom-rule-v2", "idempotency_key": "custom-revision-1"})
    assert revised.status_code == 200, revised.text
    assert revised.json()["revision"] == 2
    assert revised.json()["status"] == "ready_for_review"
    assert any(item["action"] == "custom:proposal-revision" for item in backend.audit)

    stale_revision = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/revision",
                                 headers=operator, json={"context": SCOPE, "expected_revision": 1,
                                 "production_spec": {"text": "stale"}})
    assert stale_revision.status_code == 400, stale_revision.text

    approved = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/approve",
                           headers=reviewer, json={"context": SCOPE, "expected_revision": 2,
                           "authorization_ref": "human-review-1",
                           "idempotency_key": "custom-approval-once"})
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert approved.json()["external_mutation"] == "not_executed"
    assert any(item["action"] == "custom:proposal-approve" and item["result"] == "approved"
               for item in backend.audit)
    approval_replay = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/approve",
                                  headers=reviewer, json={"context": SCOPE, "expected_revision": 2,
                                  "authorization_ref": "human-review-1",
                                  "idempotency_key": "custom-approval-once"})
    assert approval_replay.status_code == 200, approval_replay.text
    assert approval_replay.json()["evidence_id"] == approved.json()["evidence_id"]
    approval_conflict = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/approve",
                                    headers=reviewer, json={"context": SCOPE, "expected_revision": 2,
                                    "authorization_ref": "different-review",
                                    "idempotency_key": "custom-approval-once"})
    assert approval_conflict.status_code == 409, approval_conflict.text

    activation = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/activation-check",
                             headers=operator, json={"context": SCOPE,
                             "authorization_ref": "human-review-1", "correlation_id": "corr-1",
                             "current_model_version": "custom-model-v1", "current_rule_version": "custom-rule-v2"})
    assert activation.status_code == 200, activation.text
    assert activation.json()["status"] == "pending_external"
    assert activation.json()["activation_requested"] is False
    assert activation.json()["external_mutation"] == "not_executed"
    assert any(item["action"] == "custom:activation-check" and item["result"] == "pending_external"
               for item in backend.audit)
    replay = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/activation-check",
                         headers=operator, json={"context": SCOPE,
                         "authorization_ref": "human-review-1", "correlation_id": "corr-1",
                         "current_model_version": "custom-model-v1", "current_rule_version": "custom-rule-v2"})
    assert replay.status_code == 200, replay.text
    assert replay.json()["evidence_id"] == activation.json()["evidence_id"]
    conflict = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/activation-check",
                           headers=operator, json={"context": SCOPE,
                           "authorization_ref": "human-review-1", "correlation_id": "corr-1",
                           "current_model_version": "custom-model-v2", "current_rule_version": "custom-rule-v2"})
    assert conflict.status_code == 409, conflict.text

    stale = client.post("/api/products/product-1/custom/proposals/custom-proposal-1/activation-check",
                        headers=operator, json={"context": SCOPE,
                        "authorization_ref": "human-review-1", "correlation_id": "corr-2",
                        "current_model_version": "custom-model-v2", "current_rule_version": "custom-rule-v2"})
    assert stale.status_code == 200, stale.text
    assert stale.json()["status"] == "stale"
    assert stale.json()["activation_requested"] is False

    history = client.get("/api/products/product-1/custom/proposals/custom-proposal-1/history",
                        headers=operator, params=SCOPE)
    assert history.status_code == 200, history.text
    history_body = history.json()
    assert history_body["external_mutation"] == "not_executed"
    assert [item["revision"] for item in history_body["items"][:3]] == [1, 2, 3]
    assert history_body["total"] >= 4 and history_body["next_cursor"] is None
    first_history_page = client.get("/api/products/product-1/custom/proposals/custom-proposal-1/history",
                                    headers=operator, params={**SCOPE, "limit": 1})
    assert first_history_page.status_code == 200, first_history_page.text
    assert first_history_page.json()["next_cursor"] == 1
    invalid_history_limit = client.get("/api/products/product-1/custom/proposals/custom-proposal-1/history",
                                       headers=operator, params={**SCOPE, "limit": 101})
    assert invalid_history_limit.status_code == 422
    assert {item["source_type"] for item in history_body["items"]} >= {
        "operator:custom-proposal", "operator:custom-proposal-revision",
        "operator:custom-proposal-approval", "operator:custom-activation-check"}
    assert any(item["action"] == "custom:proposal-history" and item["metadata"]["count"] >= 4
               for item in backend.audit)
    product_denied = client.get("/api/products/other-product/custom/proposals/custom-proposal-1/history",
                                headers=operator, params=SCOPE)
    assert product_denied.status_code == 404

    denied = client.post("/api/products/product-1/custom/readiness", headers=operator, json={
        "context": {**SCOPE, "account_id": "foreign-account"}, "personalization_need": True,
        "regional_availability": "available", "product_suitability": "suitable",
        "eligibility": {"status": "pending"}})
    assert denied.status_code == 403

    missing_validation = client.post("/api/products/product-1/custom/proposals", headers=operator,
                                     json={**_proposal_body(), "proposal_id": "custom-proposal-missing-proof",
                                           "idempotency_key": "custom-proposal-missing-proof",
                                           "cost_evidence_refs": [], "logistics_evidence_refs": []})
    assert missing_validation.status_code == 400
    assert missing_validation.json()["error"]["code"] == "custom_validation_evidence_required"

