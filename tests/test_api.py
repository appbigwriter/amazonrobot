import pytest
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from dataclasses import asdict
from uuid import uuid4

from app.contracts import ContextScope
from team_amazon.api_service import _conversation, _diagnostic
from team_amazon.models import ProductStore
from team_amazon.workflow import Case, Task, Workflow


class HttpContractHarness:
    """HTTP contract harness only; production uses Postgres WorkerPlatform."""
    def __init__(self):
        self.products = ProductStore(); self.workflow = Workflow()
    def list_products(self, c): return [asdict(p) for p in self.products.active_products(c.operation_id)]
    def get_product(self, c, pid):
        p = self.products.products.get(pid)
        if not p or p.operation_id != c.operation_id: raise ValueError("not found")
        return {"product": asdict(p), "catalog": [], "offers": []}
    def create_product(self, c, **kw):
        p = self.products.add_product(c.operation_id, kw["name"])
        if kw.get("sku"): self.products.add_offer(p.id, c.account_id, c.marketplace_id, kw["sku"], c.currency)
        return self.get_product(c, p.id)
    def update_product(self, c, pid, **kw): return self.get_product(c, pid)
    def archive_product(self, c, pid, **kw): return asdict(self.products.archive_product(pid))
    def list_cases(self, c): return [asdict(x) for x in self.workflow.cases.values() if x.operation_id == c.operation_id]
    def create_case(self, c, **kw):
        case = Case(str(uuid4()), c.operation_id, kw["report"], kw["hypothesis"]); self.workflow.open_case(case); return asdict(case)
    def get_case(self, c, cid):
        case = self.workflow.cases[cid]; return {"case": asdict(case), "context": {}, "tasks": [asdict(t) for t in self.workflow.tasks.values() if t.case_id == cid]}
    def transition_case(self, c, cid, status, evidence=False, **kw): return asdict(self.workflow.transition_case(cid, status, evidence=evidence))
    def list_tasks(self, c, case_id=None): return [asdict(t) for t in self.workflow.tasks.values() if case_id is None or t.case_id == case_id]
    def create_task(self, c, **kw):
        t = Task(str(uuid4()), kw["case_id"], kw["title"], kw["assignee"], kw["criterion"], depends_on=tuple(kw.get("depends_on", ()))); return asdict(self.workflow.add_task(t))
    def list_proposals(self, c): return []
    def create_proposal(self, c, **kw): return {"status": "draft"}
    def approve_proposal(self, c, pid, rid): return {"status": "approved"}
    def run_diagnostic(self, scope, specialty, payload): return _diagnostic(scope, specialty, payload)
    def converse(self, scope, **kw): return _conversation(scope, **kw)


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("AUTHORITY_ADMIN", "admin-secret")
    monkeypatch.setenv("AUTHORITY_OPERATOR", "operator-secret")
    monkeypatch.setenv("AUTHORITY_READER", "reader-secret")
    for role in ("ADMIN", "OPERATOR", "READER"):
        monkeypatch.setenv(f"AUTHORITY_{role}_OPERATIONS", "op-1")
        monkeypatch.setenv(f"AUTHORITY_{role}_ACCOUNTS", "acct-1")
        monkeypatch.setenv(f"AUTHORITY_{role}_MARKETPLACES", "mkt-1")
    return TestClient(create_app(HttpContractHarness()))


def headers(token="admin-secret"):
    return {"Authorization": f"Bearer {token}"}


def context(operation="op-1", account="acct-1", marketplace="mkt-1"):
    return {"operation_id": operation, "account_id": account, "marketplace_id": marketplace, "currency": "USD", "timezone": "UTC"}


def test_health_is_public_and_unknown_api_is_json(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    missing = client.get("/api/not-a-route")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"


def test_health_remains_live_when_database_is_unavailable(monkeypatch):
    class UnavailableDb:
        def health(self):
            return False

    class Store(HttpContractHarness):
        def _db(self):
            return UnavailableDb()

    response = TestClient(create_app(Store())).get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness_fails_closed_on_missing_read_config_and_reports_redacted_status(client, monkeypatch):
    required = (
        "DATABASE_URL", "CONTROL_TOWER_SCHEMA_NAME", "CONTROL_TOWER_PROJECT_ID",
        "AMAZON_SP_API_CLIENT_ID", "AMAZON_SP_API_CLIENT_SECRET", "AMAZON_SP_API_REFRESH_TOKEN",
        "AMAZON_SP_API_SELLER_ID", "AMAZON_MARKETPLACE_ID",
    )
    for name in required:
        monkeypatch.delenv(name, raising=False)
    blocked = client.get("/api/ready")
    assert blocked.status_code == 503
    assert blocked.json()["detail"]["code"] == "configuration_incomplete"
    assert "missing" in blocked.json()["detail"]["details"]
    for name in required:
        monkeypatch.setenv(name, "configured")
    ready = client.get("/api/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["preflight_status"] == "ready_read_only"
    assert "configured" not in str(ready.json())


def test_products_crud_is_context_scoped_and_requires_role(client):
    body = {"context": context(), "name": "Mug", "asin": "B0001", "sku": "SKU-1"}
    created = client.post("/api/products", json=body, headers=headers("operator-secret"))
    assert created.status_code == 201
    product_id = created.json()["product"]["id"]
    listed = client.get("/api/products", params=context(), headers=headers("reader-secret"))
    assert listed.status_code == 200 and len(listed.json()["items"]) == 1
    assert listed.json()["next_cursor"] is None and listed.json()["total"] == 1
    denied = client.get("/api/products", params={**context(), "account_id": "other"}, headers=headers("reader-secret"))
    assert denied.status_code == 403
    archived = client.delete(f"/api/products/{product_id}", params=context(), headers=headers("operator-secret"))
    assert archived.status_code == 200 and archived.json()["archived"] is True


def test_product_offer_sku_is_unique_within_account_and_marketplace(client):
    first = client.post(
        "/api/products",
        json={"context": context(), "name": "First Mug", "asin": "B0001", "sku": "SKU-SAME"},
        headers=headers("operator-secret"),
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/products",
        json={"context": context(), "name": "Second Mug", "asin": "B0002", "sku": "SKU-SAME"},
        headers=headers("operator-secret"),
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_sku"



def test_products_bulk_archive_requires_prepare_and_reports_result(client):
    created = client.post("/api/products", json={"context": context(), "name": "Bulk Mug", "sku": "BULK-1"}, headers=headers("operator-secret"))
    product_id = created.json()["product"]["id"]
    denied = client.post("/api/products/bulk-archive", json={"context": context(), "items": [{"product_id": product_id, "expected_version": 1}]}, headers=headers("reader-secret"))
    assert denied.status_code == 403
    archived = client.post("/api/products/bulk-archive", json={"context": context(), "items": [{"product_id": product_id, "expected_version": 1}]}, headers=headers("operator-secret"))
    assert archived.status_code == 200
    assert archived.json()["status"] == "completed"
    assert len(archived.json()["items"]) == 1


def test_case_task_proposal_and_diagnostic_flow(client):
    product = client.post("/api/products", json={"context": context(), "name": "Mug", "sku": "SKU-2"}, headers=headers())
    assert product.status_code == 201
    case = client.post("/api/cases", json={"context": context(), "report": "low visits", "hypothesis": "catalog gap"}, headers=headers("operator-secret"))
    assert case.status_code == 201
    case_id = case.json()["id"]
    task = client.post("/api/tasks", json={"context": context(), "case_id": case_id, "title": "Inspect", "assignee": "agent", "criterion": "source reviewed"}, headers=headers("operator-secret"))
    assert task.status_code == 201
    diagnostic = client.post("/api/diagnostics/run", json={"context": context(), "specialty": "catalog", "payload": {"product_id": "p1", "observed": {}}}, headers=headers("operator-secret"))
    assert diagnostic.status_code == 200
    assert diagnostic.json()["result"]["status"] == "waiting_data"
    conversation = client.post("/api/conversation", json={"context": context(), "command_id": "cmd-1", "message": "diagnose this product"}, headers=headers("operator-secret"))
    assert conversation.status_code == 200
    assert "answer" in conversation.json()


def test_reader_cannot_start_executable_conversation(client):
    response = client.post("/api/conversation", json={"context": context(), "command_id": "cmd-reader", "message": "prepare a listing"}, headers=headers("reader-secret"))
    assert response.status_code == 403


def test_reader_cannot_prepare_or_approve(client):
    response = client.post("/api/products", json={"context": context(), "name": "Blocked"}, headers=headers("reader-secret"))
    assert response.status_code == 403

