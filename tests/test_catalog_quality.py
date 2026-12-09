import pytest

from team_amazon.catalog_quality import CatalogQualityError, inspect_catalog


CONTEXT = {"operation_id": "op-1", "account_id": "acct-1", "marketplace_id": "mkt-1"}


def base(**overrides):
    facts = {
        "product_id": "p-1",
        "context": CONTEXT,
        "links": [{"asin": "B0001", "sku": "SKU-1", "offer_id": "offer-1"}],
        "observed": {"title": "Old", "brand": "Acme"},
        "expected": {"title": "New"},
        "field_evidence": {"title": ["ev-title"]},
        "editable_fields": {"title": "yes"},
        "category_requirements": {"required_fields": ["brand"], "evidence_refs": ["schema-1"]},
        "base_version": "v1",
        "current_base_version": "v1",
    }
    facts.update(overrides)
    return facts


def test_existing_offer_diff_is_reviewable_and_has_evidence():
    result = inspect_catalog(base())
    assert result["status"] == "ready"
    assert result["path"] == "existing_offer"
    assert result["proposal"]["base_version"] == "v1"
    assert result["proposal"]["changes"][0]["evidence_refs"] == ["ev-title"]
    assert result["authorization_required"] is True


def test_missing_category_requirements_never_invents_required_fields():
    result = inspect_catalog(base(category_requirements=None, category_requirements_available=False))
    assert result["status"] == "waiting_data"
    assert "category_requirements" in result["missing_data"]
    assert not any(f["expected"] == "required by supplied category schema" for f in result["findings"])


def test_stale_base_blocks_proposal_and_variation_without_rules_needs_review():
    result = inspect_catalog(base(current_base_version="v2", variation_requested=True))
    assert result["status"] == "waiting_data"
    assert result["proposal"] is None
    assert "base_version_revalidation" in result["missing_data"]
    assert "variation_rules" in result["missing_data"]
    assert result["path"] == "needs_review"


def test_duplicate_sku_is_ambiguous_within_context():
    result = inspect_catalog(base(links=[
        {"asin": "B0001", "sku": "SKU-1", "offer_id": "offer-1"},
        {"asin": "B0002", "sku": "SKU-1", "offer_id": "offer-2"},
    ]))
    assert result["status"] == "needs_review"
    assert any(f["status"] == "ambiguous" for f in result["findings"])


def test_cross_context_link_is_rejected_and_no_new_catalog_is_inferred():
    with pytest.raises(CatalogQualityError, match="link_context_mismatch"):
        inspect_catalog(base(links=[{"asin": "B0001", "sku": "SKU-1", "account_id": "other"}]))
    result = inspect_catalog(base(links=[], path=None))
    assert result["path"] == "needs_review"
    assert result["status"] == "waiting_data"


def test_required_field_missing_is_explicit_without_proposal():
    result = inspect_catalog(base(observed={"title": "Old"}, expected={}))
    assert result["status"] == "waiting_data"
    assert "required:brand" in result["missing_data"]
    assert result["proposal"] is None
