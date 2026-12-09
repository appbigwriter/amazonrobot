import pytest

from team_amazon.product_dossier import (ProductDossierError, append_history, build_product_dossier,
                                         paginate_dossier_history, resolve_product_fact_conflict)


CONTEXT = {"operation_id": "op-1", "account_id": "acct-1", "marketplace_id": "mkt-1"}


def product(**overrides):
    value = {
        "product_id": "prod-1",
        "context": CONTEXT,
        "name": "Produto demonstrativo",
        "brand": "Marca",
        "offers": [{"offer_id": "offer-1", "asin": "B0001", "sku": "SKU-1"}],
    }
    value.update(overrides)
    return value


def modules(**overrides):
    value = {name: {"state": "available", "metrics": {"source": name}}
             for name in ("listing", "discovery", "custom", "logistics", "economics", "cases", "history")}
    value["ads"] = {"state": "disabled", "explanation": "Ads integration is not enabled"}
    value.update(overrides)
    return value


def test_dossier_links_plan_history_and_contextual_modules_without_inventing_ads():
    result = build_product_dossier(
        product(), context=CONTEXT,
        plan={"owner": "operator-1", "next_action": "Revisar evidência", "status": "open"},
        history=[{"event_id": "evt-1", "kind": "diagnostic_opened", "actor": "operator-1",
                   "occurred_at": "2026-12-09T10:00:00Z", "evidence_refs": ["ev-1"]}],
        modules=modules(),
    )
    assert result["status"] == "waiting_data"  # Ads is intentionally unavailable.
    assert result["plan"]["owner"] == "operator-1"
    assert result["history"]["state"] == "available"
    assert result["history"]["events"][0]["evidence_refs"] == ["ev-1"]
    assert result["modules"]["ads"]["state"] == "disabled"
    assert result["modules"]["ads"]["metrics"] is None
    assert "module:ads" in result["missing_data"]
    assert result["external_mutation"] == "not_executed"


def test_missing_plan_and_history_are_explicit_not_empty_success():
    result = build_product_dossier(product(), context=CONTEXT, modules={})
    assert result["status"] == "waiting_data"
    assert result["plan"]["state"] == "unavailable"
    assert result["history"]["state"] == "unavailable"
    assert "plan" in result["missing_data"] and "history" in result["missing_data"]
    assert all(module["metrics"] is None for module in result["modules"].values())


def test_offer_context_mismatch_is_visible_and_does_not_rebind_offer():
    result = build_product_dossier(
        product(offers=[{"offer_id": "offer-2", "asin": "B0002", "sku": "SKU-2", "account_id": "other"}]),
        context=CONTEXT,
    )
    assert result["offers"][0]["state"] == "context_mismatch"
    assert "offer:0:context" in result["missing_data"]
    assert result["offers"][0]["account_id"] == "other"


def test_cross_context_product_and_denied_access_fail_closed():
    with pytest.raises(ProductDossierError, match="context_mismatch"):
        build_product_dossier(product(context={**CONTEXT, "account_id": "other"}), context=CONTEXT)
    with pytest.raises(ProductDossierError, match="access_denied"):
        build_product_dossier(product(), context=CONTEXT, access_allowed=False)


def test_append_history_requires_optimistic_version_and_preserves_prior_events():
    current = build_product_dossier(product(), context=CONTEXT, history=[], modules={})
    updated = append_history(current, {"event_id": "evt-2", "kind": "plan_updated", "actor": "operator-1"},
                             expected_version=1)
    assert updated["history"]["version"] == 2
    assert [event["event_id"] for event in updated["history"]["events"]] == ["evt-2"]
    with pytest.raises(ProductDossierError, match="dossier_version_conflict"):
        append_history(updated, {"event_id": "evt-3", "kind": "x"}, expected_version=1)
    with pytest.raises(ProductDossierError, match="history_event_duplicate"):
        append_history(updated, {"event_id": "evt-2", "kind": "x"}, expected_version=2)


def test_invalid_plan_and_module_are_rejected_instead_of_silently_downgraded():
    with pytest.raises(ProductDossierError, match="plan_must_be_object"):
        build_product_dossier(product(), context=CONTEXT, plan="unknown")
    with pytest.raises(ProductDossierError, match="module_state_invalid"):
        build_product_dossier(product(), context=CONTEXT, modules={"ads": {"state": "healthy"}})


def test_dossier_links_case_owner_next_action_status_and_evidence_in_context():
    result = build_product_dossier(
        product(), context=CONTEXT, cases=[{"case_id": "case-1", "owner": "operator-1",
                                            "next_action": "Revalidar readback", "status": "investigating",
                                            "evidence_refs": ["ev-case"], "context": CONTEXT}],
        modules=modules())
    assert result["cases"][0]["owner"] == "operator-1"
    assert result["cases"][0]["next_action"] == "Revalidar readback"
    assert result["cases"][0]["evidence_refs"] == ["ev-case"]
    assert "cases" not in result["missing_data"]


def test_dossier_case_missing_plan_fields_or_foreign_context_stays_pending():
    missing = build_product_dossier(product(), context=CONTEXT,
                                    cases=[{"case_id": "case-1", "status": "investigating"}], modules=modules())
    assert "case:0:owner" in missing["missing_data"] and "case:0:next_action" in missing["missing_data"]
    foreign = build_product_dossier(product(), context=CONTEXT,
                                    cases=[{"case_id": "case-2", "owner": "x", "next_action": "Review",
                                            "status": "open", "context": {**CONTEXT, "account_id": "other"}}],
                                    modules=modules())
    assert "case:0:context" in foreign["missing_data"]


def test_dossier_preserves_facts_origin_unit_status_and_evidence():
    result = build_product_dossier(product(facts=[
        {"attribute": "material", "value": "Nylon", "unit": None, "origin": "ev-material",
         "status": "confirmed", "evidence_refs": ["ev-material"]},
        {"attribute": "title", "value": "Sugestão", "origin": "operator", "status": "suggested"},
    ]), context=CONTEXT, modules=modules(), cases=[])
    assert result["facts"][0]["status"] == "confirmed"
    assert result["facts"][0]["evidence_refs"] == ["ev-material"]
    assert result["facts"][1]["status"] == "suggested"
    assert "facts" not in result["missing_data"]


def test_dossier_factual_missing_evidence_or_invalid_status_stays_pending_or_rejects():
    result = build_product_dossier(product(facts=[{"attribute": "weight", "value": "1", "status": "observed"}]),
                                    context=CONTEXT, modules=modules(), cases=[])
    assert "fact:0:evidence" in result["missing_data"]
    with pytest.raises(ProductDossierError, match="fact_status_invalid"):
        build_product_dossier(product(facts=[{"attribute": "weight", "value": "1", "status": "healthy"}]),
                              context=CONTEXT, modules=modules(), cases=[])


def test_dossier_preserves_conflicting_facts_and_exposes_pending_resolution():
    result = build_product_dossier(product(facts=[
        {"attribute": "weight", "value": "1 kg", "status": "observed", "evidence_refs": ["ev-a"]},
        {"attribute": "weight", "value": "2 kg", "status": "observed", "evidence_refs": ["ev-b"]},
    ]), context=CONTEXT, modules=modules(), cases=[])
    assert result["facts"][0]["value"] == "1 kg" and result["facts"][1]["value"] == "2 kg"
    assert result["fact_conflicts"][0]["attribute"] == "weight"
    assert set(result["fact_conflicts"][0]["evidence_refs"]) == {"ev-a", "ev-b"}
    assert "fact_conflict:weight" in result["missing_data"]


def test_product_fact_conflict_resolution_preserves_values_and_versions_evidence():
    current = build_product_dossier(product(facts=[
        {"attribute": "weight", "value": "1 kg", "status": "observed", "evidence_refs": ["ev-a"]},
        {"attribute": "weight", "value": "2 kg", "status": "observed", "evidence_refs": ["ev-b"]},
    ]), context=CONTEXT, modules=modules(), cases=[])
    resolved = resolve_product_fact_conflict(current, attribute="weight", selected_fact_index=0,
                                              rationale="Documento mais recente", evidence_refs=["ev-a"],
                                              expected_version=1)
    assert resolved["version"] == 2 and resolved["fact_conflicts"][0]["status"] == "resolved"
    assert resolved["facts"][0]["value"] == "1 kg" and resolved["facts"][1]["value"] == "2 kg"
    assert "fact_conflict:weight" not in resolved["missing_data"]
    with pytest.raises(ProductDossierError, match="dossier_version_conflict"):
        resolve_product_fact_conflict(current, attribute="weight", selected_fact_index=0,
                                      rationale="Stale", evidence_refs=["ev-a"], expected_version=2)


def test_product_fact_conflict_resolution_rejects_unlinked_evidence_or_index():
    current = build_product_dossier(product(facts=[
        {"attribute": "weight", "value": "1 kg", "status": "observed", "evidence_refs": ["ev-a"]},
        {"attribute": "weight", "value": "2 kg", "status": "observed", "evidence_refs": ["ev-b"]},
    ]), context=CONTEXT, modules=modules(), cases=[])
    with pytest.raises(ProductDossierError, match="selected_fact_not_in_conflict"):
        resolve_product_fact_conflict(current, attribute="weight", selected_fact_index=9, rationale="x",
                                      evidence_refs=["ev-a"], expected_version=1)
    with pytest.raises(ProductDossierError, match="conflict_evidence_not_linked"):
        resolve_product_fact_conflict(current, attribute="weight", selected_fact_index=0, rationale="x",
                                      evidence_refs=["other"], expected_version=1)


def test_dossier_history_rejects_stale_top_level_version_after_fact_resolution():
    current = build_product_dossier(product(facts=[
        {"attribute": "weight", "value": "1 kg", "status": "observed", "evidence_refs": ["ev-a"]},
        {"attribute": "weight", "value": "2 kg", "status": "observed", "evidence_refs": ["ev-b"]},
    ]), context=CONTEXT, modules=modules(), cases=[])
    resolved = resolve_product_fact_conflict(current, attribute="weight", selected_fact_index=0,
                                              rationale="Fonte recente", evidence_refs=["ev-a"], expected_version=1)
    with pytest.raises(ProductDossierError, match="dossier_version_conflict"):
        append_history(resolved, {"event_id": "evt-stale", "kind": "x"}, expected_version=1)
    updated = append_history(resolved, {"event_id": "evt-current", "kind": "fact_reviewed"}, expected_version=2)
    assert updated["version"] == 3 and updated["history"]["version"] == 3


def test_dossier_history_rejects_malformed_evidence_or_context_before_version_change():
    current = build_product_dossier(product(), context=CONTEXT, history=[], modules={})
    with pytest.raises(ProductDossierError, match="history_evidence_refs_invalid"):
        append_history(current, {"event_id": "evt", "kind": "x", "evidence_refs": [""]}, expected_version=1)
    malformed = {**current, "context": {"operation_id": "op-1", "account_id": "acct-1"}}
    with pytest.raises(ProductDossierError, match="marketplace_id_required"):
        append_history(malformed, {"event_id": "evt", "kind": "x"}, expected_version=1)


def test_dossier_history_is_contextual_and_paginated():
    current = build_product_dossier(product(), context=CONTEXT, history=[], modules={})
    current = append_history(current, {"event_id": "evt-1", "kind": "fact_reviewed"}, expected_version=1)
    current = append_history(current, {"event_id": "evt-2", "kind": "case_linked"}, expected_version=2)
    first = paginate_dossier_history(current, cursor=0, limit=1)
    assert first["total"] == 2 and first["next_cursor"] == 1 and first["items"][0]["sequence"] == 1
    second = paginate_dossier_history(current, cursor=1, limit=1)
    assert second["next_cursor"] is None and second["items"][0]["event_id"] == "evt-2"
    assert second["version"] == 3 and second["external_mutation"] == "not_executed"


def test_dossier_history_page_validates_cursor_limit_and_empty_history():
    current = build_product_dossier(product(), context=CONTEXT, history=[], modules={})
    with pytest.raises(ProductDossierError, match="history_cursor_invalid"):
        paginate_dossier_history(current, cursor=-1)
    with pytest.raises(ProductDossierError, match="history_limit_invalid"):
        paginate_dossier_history(current, limit=101)
    empty = paginate_dossier_history(current)
    assert empty["missing_data"] == ["history_events"]
