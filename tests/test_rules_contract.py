from team_amazon.rules import RuleError, register_rule, retrieve_rules, update_rule, validate_applicability


def raw(**overrides):
    value = {
        "rule_id": "rule-1", "version": "v1", "source_ref": "doc-1", "source_kind": "official",
        "consulted_at": "2026-12-09T10:00:00Z", "scope": {"marketplace_ids": ["BR"], "categories": ["HOME"]},
        "status": "reviewed", "summary": "Use the category-specific attributes.", "support_refs": ["e-1"],
        "affected_decisions": ["listing-1"],
    }
    value.update(overrides)
    return value


def test_register_requires_context_and_keeps_unbacked_summary_draft():
    result = register_rule(raw(source_ref=None, support_refs=[], status="reviewed"))
    assert result["status"] == "draft"
    assert set(result["missing_data"]) == {"source_ref", "support_refs"}


def test_rule_registration_rejects_invalid_source_and_timestamp():
    try:
        register_rule(raw(source_kind="webpage"))
    except RuleError as exc:
        assert exc.code == "source_kind_invalid"
    else:
        raise AssertionError("invalid source kind accepted")
    try:
        register_rule(raw(consulted_at="yesterday"))
    except RuleError as exc:
        assert exc.code == "consulted_at_invalid"
    else:
        raise AssertionError("invalid timestamp accepted")


def test_applicability_is_contextual_and_region_mismatch_is_conditioned():
    rule = register_rule(raw())
    assert validate_applicability(rule, context={"marketplace_id": "BR", "category": "HOME"})["status"] == "applicable"
    conditioned = validate_applicability(rule, context={"marketplace_id": "US", "category": "HOME"})
    assert conditioned["status"] == "conditioned"
    assert "marketplace_or_category_scope" in conditioned["missing_data"]


def test_conflicts_remain_explicit_and_do_not_become_ready():
    left = register_rule(raw())
    right = register_rule(raw(rule_id="rule-2", summary="Use another attribute."))
    result = validate_applicability(left, context={"marketplace_id": "BR", "category": "HOME"}, competing_rules=[right])
    assert result["status"] == "conflicting"
    retrieved = retrieve_rules([left, right], context={"marketplace_id": "BR", "category": "HOME"})
    assert retrieved["status"] == "inconclusive" and "rule_conflict_or_scope_review" in retrieved["missing_data"]


def test_retrieval_returns_evidence_and_never_execution_effect():
    rule = register_rule(raw())
    result = retrieve_rules([rule], context={"marketplace_id": "BR", "category": "HOME"})
    assert result["status"] == "ready"
    assert result["evidence_refs"] == ["e-1"]
    assert result["execution_effect"] is False and result["authorization_unchanged"] is True


def test_stale_and_retired_versions_are_not_retrieved():
    stale = register_rule(raw(status="stale"))
    retired = register_rule(raw(rule_id="rule-2", status="retired"))
    result = retrieve_rules([stale, retired], context={"marketplace_id": "BR", "category": "HOME"})
    assert result["status"] == "inconclusive" and result["rules"] == []


def test_update_preserves_history_and_marks_affected_reassessment():
    current = update_rule(register_rule(raw()), raw(version="v2", summary="Updated condition."), affected_decisions=["listing-1", "case-2"])
    assert current["supersedes"] == "rule-1:v1"
    assert current["historical_version"]["version"] == "v1"
    assert current["reassessment_required"] is True


def test_update_rejects_cross_rule_identity():
    try:
        update_rule(register_rule(raw()), raw(rule_id="rule-2"))
    except RuleError as exc:
        assert exc.code == "rule_identity_mismatch"
    else:
        raise AssertionError("cross-rule update accepted")
