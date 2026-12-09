import pytest

from team_amazon.listing_diff import ListingDiffError, prepare_listing_proposal, verify_listing_result


def package(**overrides):
    value = {
        "product_id": "p-1", "marketplace_id": "mkt-1", "base_version": "facts-v1", "rules_available": True,
        "fields": [
            {"name": "title", "value": "Mochila nova", "claim_refs": ["ev-title"], "validation": "valid"},
            {"name": "material", "value": "Nylon", "claim_refs": ["ev-material"], "claim_required": True, "validation": "valid"},
        ],
        "claims": [{"field": "material", "text": "Feita em nylon", "evidence_refs": ["ev-material"]}],
        "assets": [{"id": "hero", "type": "image", "stage": "validated", "authorized": True, "requirements": []}],
        "previous_fields": {"title": "Mochila antiga", "material": "Nylon"}, "approved_version": "facts-v1",
    }
    value.update(overrides)
    return value


def test_listing_proposal_contains_evidence_and_review_status_without_publication():
    proposal = prepare_listing_proposal(package(), proposal_id="prop-1", expected_base_version="facts-v1")
    assert proposal["status"] == "ready_for_review"
    assert proposal["changes"] == [{"field": "title", "from": "Mochila antiga", "to": "Mochila nova",
                                     "evidence_refs": ["ev-title"], "verification": "re-read same field at expected base"}]
    assert proposal["publication_status"] == "not_executed"


def test_missing_evidence_keeps_diff_waiting_data():
    result = prepare_listing_proposal(package(fields=[{"name": "title", "value": "Novo", "claim_refs": [], "validation": "valid"}],
                                              previous_fields={"title": "Antigo"}),
                                       proposal_id="prop-1", expected_base_version="facts-v1")
    assert result["status"] == "waiting_data"
    assert "evidence:title" in result["missing_data"]


def test_stale_base_blocks_proposal_even_when_content_is_valid():
    result = prepare_listing_proposal(package(), proposal_id="prop-1", expected_base_version="facts-v2")
    assert result["status"] == "blocked"
    assert "base_version_revalidation" in result["missing_data"]


def test_no_diff_is_not_a_publishable_proposal():
    result = prepare_listing_proposal(package(previous_fields={"title": "Mochila nova", "material": "Nylon"}),
                                      proposal_id="prop-1", expected_base_version="facts-v1")
    assert result["status"] == "waiting_data" and "listing_changes" in result["missing_data"]


def test_verification_requires_same_base_and_observed_field_values():
    proposal = prepare_listing_proposal(package(), proposal_id="prop-1", expected_base_version="facts-v1")
    verified = verify_listing_result(proposal, {"fields": {"title": "Mochila nova"}}, observed_base_version="facts-v1")
    assert verified["status"] == "verified" and verified["verified"] is True
    stale = verify_listing_result(proposal, {"fields": {"title": "Mochila nova"}}, observed_base_version="facts-v2")
    assert stale["status"] == "stale"
    mismatch = verify_listing_result(proposal, {"fields": {"title": "Mochila antiga"}}, observed_base_version="facts-v1")
    assert mismatch["status"] == "not_confirmed" and mismatch["mismatches"] == ["title"]


def test_invalid_package_shapes_remain_sanitized_contract_errors():
    with pytest.raises(ListingDiffError, match="product_id_required"):
        prepare_listing_proposal({"product_id": ""}, proposal_id="p", expected_base_version="v1")
