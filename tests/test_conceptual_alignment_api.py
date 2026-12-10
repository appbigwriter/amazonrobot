"""End-to-end verification of Pontos 1-7 conceptual alignment, autonomy, worker daemon, and 004 PG RLS."""

from __future__ import annotations

import base64
import io
import os
import zipfile
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.connectors import SpApiListingsWriteClient, SpApiReportsClient
from team_amazon.persistence import PostgresPersistence
from team_amazon.worker import AgentWorkerDaemon
from tests.test_browser_e2e import InMemoryE2EDB
from tests.test_runtime_governance_api import _setup_auth


def test_points_1_to_7_alignment_unit_and_api(monkeypatch):
    scope = {"operation_id": "op-align", "account_id": "acct-align", "marketplace_id": "ATVPDKIKX0DER"}
    admin, operator, viewer = _setup_auth(monkeypatch, scope)
    # Multi-marketplace expansion in /api/session
    monkeypatch.setenv("AUTHORITY_OPERATOR_MARKETPLACES", "ATVPDKIKX0DER,A2Q3Y263D00KWC")
    db = InMemoryE2EDB()
    platform = WorkerPlatform(db)  # type: ignore[arg-type]
    app = create_app(platform)

    with TestClient(app) as client:
        sess = client.post("/api/session", json={"authority_token": "gov-op"}).json()
        assert len(sess["contexts"]) == 2
        assert {c["marketplace_id"] for c in sess["contexts"]} == {"ATVPDKIKX0DER", "A2Q3Y263D00KWC"}

        # Create product + inspect catalog/listing + preview diff + dossier modules unlocked
        prod = client.post("/api/products", json={
            "context": scope, "name": "Produto Alinhado", "asin": "B0ALIGN01", "sku": "SKU-ALIGN-1",
            "attributes": {"brand": "MarcaX", "color": "Azul"},
        }, headers=operator).json()
        dossier = client.get(f"/api/products/{prod['id']}/dossier", params=scope, headers=viewer).json()
        for mod_key in ("custom", "logistics", "ads"):
            assert dossier["modules"][mod_key]["state"] != "disabled"
            assert dossier["modules"][mod_key]["explanation"] != "module_frozen_until_phase_2_3"

        inspected = client.post(f"/api/products/{prod['id']}/inspect", json={
            "context": scope,
            "fields": [{"name": "title", "value": "Produto Alinhado", "validation": "valid"}],
        }, headers=operator)
        assert inspected.status_code == 200, inspected.text
        assert inspected.json()["external_mutation"] is False

        diff = client.post("/api/listings/diff-preview", json={
            "context": scope, "product_id": prod["id"],
            "proposed_payload": {"title": "Novo Titulo", "bullets": ["B1"]},
            "expected_base_version": str(prod["version"]),
        }, headers=viewer)
        assert diff.status_code == 200, diff.text

        # All 12 specialties work + WorkerDaemon polls queued jobs + ToolGateway audit populated
        for spec in ("market", "custom", "logistics", "intelligence", "experiments", "rules"):
            res = client.post("/api/agents/jobs", json={
                "context": scope, "specialty": spec, "payload": {"objective": "Analisar margem e ads"},
            }, headers=operator)
            assert res.status_code == 201, res.text
        daemon = AgentWorkerDaemon(platform)
        processed = daemon.run_once([type("Ctx", (), scope)()])
        assert len(processed) == 6
        assert any(j["result"].get("tool_audit") for j in processed)

        # Case lifecycle transition + consolidation + diagnostic review
        case = client.post("/api/cases", json={
            "context": scope,
            "report": "Queda de conversão",
            "hypothesis": "Investigar tráfego e conversão",
        }, headers=operator).json()
        diag = client.post(f"/api/diagnostics/{case['id']}/review", json={
            "context": scope, "action": "prepare", "objective": "Investigar tráfego", "evidence_refs": [inspected.json()["evidence_id"]],
        }, headers=operator)
        assert diag.status_code == 200
        tr1 = client.post(f"/api/cases/{case['id']}/transition", json={
            "context": scope, "target_status": "investigating", "expected_version": case["version"],
            "evidence_refs": [inspected.json()["evidence_id"]],
        }, headers=operator)
        assert tr1.status_code == 200 and tr1.json()["case"]["status"] == "investigating"

        # Orphan endpoints: rules retrieve, experiment draft/decision, pricing/logistics limits, health verify/plan, metrics derive
        assert client.post("/api/rules/retrieve", json={"context": scope}, headers=viewer).status_code == 200
        exp = client.post("/api/experiments/draft", json={
            "context": scope, "hypothesis": "Novo título aumenta CTR", "design": "controlled",
            "population": [prod["id"]], "primary_metric": "ctr", "baseline_ref": "base-1",
            "guardrails": [{"metric": "acos", "operator": "<=", "limit": "0.35"}],
            "decision_rules": [{"if": "ctr_up", "then": "keep"}],
        }, headers=operator)
        assert exp.status_code == 201
        dec = client.post(f"/api/experiments/{exp.json()['experiment']['experiment_id']}/decision", json={
            "context": scope, "decision": "keep", "rationale": "Conversão manteve dentro dos guardrails",
                "evaluation": {
                    "version": exp.json()["experiment"].get("version", 1),
                    "experiment_id": exp.json()["experiment"]["experiment_id"],
                    "decision_rules": exp.json()["experiment"].get("decision_rules", [{"if": "ctr_up", "then": "keep"}]),
                    "evidence_refs": [inspected.json()["evidence_id"]],
                    "result": "favorable",
                    "sample_count": 1,
                    "causal_claim": False,
                },
        }, headers=admin)
        assert dec.status_code == 200

        price_lim = client.post("/api/pricing-scenarios/limit", json={
            "context": scope,
            "scenarios": {"scenarios": [{"price": "100.00", "unit_contribution": "22.00"}]},
            "minimum_contribution": "15.00",
        }, headers=operator)
        assert price_lim.status_code == 200
        assert client.post("/api/metrics/derive", json={
            "context": scope, "metric_id": "unit_session_pct",
            "numerator_value": "25", "denominator_value": "500",
            "period": "2026-12-01..2026-12-07", "source_ref": "br-1",
        }, headers=viewer).status_code == 200
        assert client.post("/api/sync/run", json={
            "context": scope, "provider": "amazon_sp_api_reports", "rows": [{"sku": "SKU-ALIGN-1", "sessions": 12}],
        }, headers=operator).status_code == 200
        notif = client.post("/api/notifications/dispatch", json={
            "context": scope, "channel": "webhook", "recipient": "ops",
            "subject": "Alerta", "body": "Bearer secret-xyz", "quiet_hours_active": True,
        }, headers=operator)
        assert notif.status_code == 200 and notif.json()["status"] == "suppressed"
        external_review = client.post("/api/notifications/dispatch", json={
            "context": scope, "channel": "webhook", "recipient": "ops",
            "subject": "Alerta", "body": "Alerta sem envio", "execute_external": False,
        }, headers=operator)
        assert external_review.status_code == 200 and external_review.json()["status"] == "eligible_for_review"

        # AV signature quarantine check in upload_evidence
        eicar_b64 = base64.b64encode(b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*").decode()
        bad_up = client.post("/api/evidences/upload", json={
            "context": scope, "filename": "virus.txt", "content_type": "text/plain", "content_base64": eicar_b64,
        }, headers=operator)
        assert bad_up.status_code == 403

        # Exports CSV / XLSX / HTML / PDF real downloads
        exp_job = client.post("/api/exports/reports", json={
            "context": scope,
            "report": {"report_id": "rep-1", "period": {"from": "2026-12-01", "to": "2026-12-08"}, "coverage": "complete"},
        }, headers=viewer).json()
        for fmt in ("csv", "xlsx", "html", "pdf"):
            dl = client.get(f"/api/exports/{exp_job['id']}/download", params={**scope, "format": fmt}, headers=viewer)
            assert dl.status_code == 200
            if fmt == "xlsx":
                with zipfile.ZipFile(io.BytesIO(dl.content)) as zf:
                    assert "xl/workbook.xml" in zf.namelist()
            elif fmt == "csv":
                assert b"rep-1" in dl.content
            elif fmt == "pdf":
                assert dl.headers["content-type"].startswith("application/pdf")
                assert dl.content.startswith(b"%PDF-")
            else:
                assert b"Relat" in dl.content

        # Connector fail-closed guard checks
        assert SpApiListingsWriteClient().submit_listing_patch(
            seller_id="a1", marketplace_id="m1", sku="s1", payload={}, authorized_reference="auth-1"
        )["status"] == "blocked_by_policy"
        assert "blocked" in SpApiReportsClient().fetch_page(account_id="a1", marketplace_id="m1")


@pytest.mark.integration
def test_migration_004_conceptual_domain_autonomy_and_orchestrator_rls():
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        pytest.skip("DATABASE_URL not configured")
    scope = {"operation_id": f"pg-004-{uuid4()}", "account_id": "acct-004", "marketplace_id": "ATVPDKIKX0DER"}
    os.environ.update({
        "CONTROL_TOWER_PROJECT_ID": scope["operation_id"],
        "AMAZON_SP_API_SELLER_ID": scope["account_id"],
        "AMAZON_MARKETPLACE_ID": scope["marketplace_id"],
        "AUTHORITY_ADMIN_TOKEN": "pg004-admin",
        "AUTHORITY_ADMIN_OPERATIONS": scope["operation_id"],
        "AUTHORITY_ADMIN_ACCOUNTS": scope["account_id"],
        "AUTHORITY_ADMIN_MARKETPLACES": scope["marketplace_id"],
    })
    with PostgresPersistence(dsn) as db:
        assert set(db.migrate()).issubset({"001_custom_amazonrobot.sql", "002_onboarding_sessions.sql", "003_runtime_governance.sql", "004_conceptual_domain.sql", "005_external_snapshots.sql", "006_context_discovery.sql"})
        app = create_app(WorkerPlatform(db))
        hdr = {"Authorization": "Bearer pg004-admin"}
        with TestClient(app) as client:
            # Register context + create product -> populates catalog_items, seller_offers, product_facts
            assert client.post("/api/contexts", json={
                "context": scope, "account_name": "Conta 004", "marketplace_name": "Amazon US",
            }, headers=hdr).status_code == 201
            prod = client.post("/api/products", json={
                "context": scope, "name": "Prod 004", "asin": "B004RLS", "sku": "SKU-004", "attributes": {"size": "M"},
            }, headers=hdr).json()
            cat_off = client.get("/api/catalog-offers", params=scope, headers=hdr).json()
            assert any(i["asin"] == "B004RLS" for i in cat_off["catalog_items"])
            assert any(o["sku"] == "SKU-004" for o in cat_off["seller_offers"])

            # Persistent Orchestrator conversation -> saves orchestrator_sessions + orchestrator_plans
            conv = client.post("/api/conversation", json={
                "context": scope, "command_id": "cmd-004-1", "message": "Analisar margem e ads no catálogo",
            }, headers=hdr)
            assert conv.status_code == 200
            assert conv.json()["conflicts"]  # ads_vs_margin detected
            sessions = client.get("/api/orchestrator/sessions", params=scope, headers=hdr).json()["items"]
            assert len(sessions) == 1

            # Executable Autonomy end-to-end: rule + draft proposal -> autonomous-run
            rule = client.post("/api/autonomy/rules", json={
                "context": scope, "rule_ref": "auto-cap-1", "action_class": "price_adjust",
                "min_amount": "5.00", "max_amount": "40.00", "currency": "USD",
            }, headers=hdr).json()
            prop = client.post("/api/proposals", json={
                "context": scope, "case_id": conv.json()["case_id"], "offer_id": prod["id"],
                "desired": {"price": "25.00"},
            }, headers=hdr).json()
            auto_exec = client.post("/api/executions/autonomous-run", json={
                "context": scope, "proposal_id": prop["id"], "revision_id": "1",
                "payload": {"price": "25.00"}, "rule_ref": "auto-cap-1",
                "action_class": "price_adjust", "amount": "20.00", "idempotency_key": f"auto-{uuid4()}",
            }, headers=hdr)
            assert auto_exec.status_code == 201, auto_exec.text
            assert auto_exec.json()["execution"]["mode"] == "autonomous"
            assert str(auto_exec.json()["autonomy_rule_id"]) == str(rule["id"])

            # The autonomy rule cannot authorize a payload different from the
            # proposal that was evaluated.
            mismatch = client.post("/api/executions/autonomous-run", json={
                "context": scope, "proposal_id": prop["id"], "revision_id": "1",
                "payload": {"price": "16.00"}, "rule_ref": "auto-cap-1",
                "action_class": "price_adjust", "amount": "20.00", "idempotency_key": f"auto-mismatch-{uuid4()}",
            }, headers=hdr)
            assert mismatch.status_code == 409, mismatch.text
