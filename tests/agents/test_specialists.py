from app.agents import AccountHealthAgent, CatalogAgent, FinanceAgent, LogisticsAgent


SCOPE = {"scope": {"account_id": "a1", "marketplace_id": "m1", "product_ids": ["p1"]}}


def test_health_does_not_claim_healthy_when_notices_are_absent():
    result = AccountHealthAgent().analyze(SCOPE)
    assert result.status == "waiting_data"
    assert "notices" in result.missing_data
    assert result.findings[0].classification == "unavailable"


def test_catalog_produces_reviewable_proposal_without_mutating_external_state():
    result = CatalogAgent().analyze({**SCOPE, "product_id": "p1", "observed": {"title": "x"}, "expected": {"title": "y"}})
    assert result.proposals and result.proposals[0].authorization_required
    assert any(item.code == "mismatch-title" for item in result.findings)


def test_catalog_does_not_complete_without_product_identity():
    result = CatalogAgent().analyze({**SCOPE, "observed": {"title": "x"}})
    assert result.status == "waiting_data"
    assert "product_id" in result.missing_data


def test_finance_keeps_missing_cost_explicit():
    result = FinanceAgent().simulate({**SCOPE, "price": 20})
    assert result.status == "waiting_data"
    assert "unit_cost" in result.missing_data


def test_logistics_blocks_expansion_on_stockout():
    result = LogisticsAgent().diagnose({**SCOPE, "stock": 0, "capacity": 10})
    assert any(item.code == "stockout" for item in result.findings)

