import pytest

from team_amazon.listing_quality import ListingQualityError, validate_listing_package


def package(**overrides):
    value = {
        "product_id": "p-1",
        "marketplace_id": "mkt-1",
        "base_version": "facts-v1",
        "rules_available": True,
        "fields": [
            {"name": "title", "value": "Mochila", "claim_refs": ["ev-title"], "validation": "valid"},
            {"name": "material", "value": "Nylon", "claim_refs": ["ev-material"], "claim_required": True, "validation": "valid"},
        ],
        "claims": [{"field": "material", "text": "Feita em nylon", "evidence_refs": ["ev-material"]}],
        "assets": [{"id": "hero", "type": "image", "stage": "validated", "authorized": True, "requirements": ["real-product"]}],
        "aplus_requested": False,
    }
    value.update(overrides)
    return value


def test_complete_package_is_ready_for_review_but_not_published():
    result = validate_listing_package(package())
    assert result["publication_ready"] is True
    assert result["status"] == "ready_for_review"
    assert result["external_publication"] == "not_executed"
    assert result["authorization_required"] is True


def test_claim_without_evidence_and_conflicting_field_are_blocking():
    result = validate_listing_package(package(
        fields=[{"name": "material", "value": "Nylon", "claim_required": True, "conflict": True}],
        claims=[{"field": "material", "text": "Certificado", "evidence_refs": [], "conflict": True}],
    ))
    assert result["publication_ready"] is False
    assert "conflict:material" in result["missing_data"]
    assert "evidence:material" in result["missing_data"]


def test_rules_assets_and_aplus_unknown_do_not_become_ready():
    result = validate_listing_package(package(
        rules_available=False,
        assets=[{"id": "hero", "type": "image", "stage": "brief", "authorized": "unknown"}],
        aplus_requested=True,
    ))
    assert result["publication_ready"] is False
    assert "marketplace_rules" in result["missing_data"]
    assert "asset_validation:hero" in result["missing_data"]
    assert "asset_authorization:hero" in result["missing_data"]
    assert "aplus_eligibility" in result["missing_data"]


def test_diff_requires_new_approval_and_invalidates_old_approval():
    result = validate_listing_package(package(
        previous_fields={"title": "Título antigo"},
        approved_version="other-v1",
    ))
    assert result["diff"] == [{"field": "material", "from": None, "to": "Nylon"}, {"field": "title", "from": "Título antigo", "to": "Mochila"}]
    assert result["publication_ready"] is False
    assert "approval_revalidation" in result["missing_data"]


def test_aplus_confirmed_and_no_material_change_can_be_ready():
    result = validate_listing_package(package(aplus_requested=True, aplus_eligible=True, approved_version="facts-v1"))
    assert result["publication_ready"] is True


@pytest.mark.parametrize("override,code", [
    ({"product_id": ""}, "product_id_required"),
    ({"fields": {}}, "fields_must_be_list"),
    ({"claims": [{"field": "title", "text": "x", "evidence_refs": "secret"}]}, "evidence_refs_invalid"),
    ({"assets": [{"id": "x", "type": "image", "stage": "final", "authorized": True}]}, "asset_stage_invalid"),
])
def test_listing_contract_rejects_invalid_shapes(override, code):
    with pytest.raises(ListingQualityError, match=code):
        validate_listing_package(package(**override))
