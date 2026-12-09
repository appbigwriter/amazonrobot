import pytest

from team_amazon.onboarding_flow import (OnboardingError, add_onboarding_product, add_onboarding_source,
                                         create_onboarding_session, next_onboarding_questions, prepare_diagnostic,
                                         record_diagnostic_preparation, resolve_onboarding_contradiction,
                                         save_onboarding_answer)


def session(**context):
    value = {"operation_id": "op-1", "account_id": "acct-1", "marketplace_id": "mkt-1"}
    value.update(context)
    return create_onboarding_session(session_id="sess-1", context=value)


def complete_session():
    current = session()
    current = save_onboarding_answer(current, field="objective", value="diagnose catalog", source_type="provided", source_ref="form-1", expected_revision=1)
    current["sources"] = [{"source_ref": "import-1", "mode": "assisted"}]
    current = add_onboarding_product(current, product={"product_id": "p-1", "asin": "B1", "sku": "SKU1", "source_ref": "import-1"}, expected_revision=2)
    return current


def test_draft_preserves_context_and_missing_progress():
    result = session(marketplace_id=None)
    assert result["status"] == "draft"
    assert set(result["missing_data"]) == {"marketplace_id", "objective", "products", "sources"}
    with pytest.raises(OnboardingError, match="marketplace_id_invalid"):
        create_onboarding_session(session_id="bad", context={"operation_id": "op-1", "account_id": "acct-1",
                                                              "marketplace_id": 123})


def test_answer_is_versioned_and_unknown_is_explicit():
    current = session()
    known = save_onboarding_answer(current, field="objective", value="catalog", source_type="provided", source_ref="form-1", expected_revision=1)
    unknown = save_onboarding_answer(known, field="brand", value=None, source_type="assisted", source_ref="operator-1", expected_revision=2)
    assert known["revision"] == 2 and known["answers"]["objective"]["known"] is True
    assert unknown["answers"]["brand"]["known"] is False
    with pytest.raises(OnboardingError, match="marketplace_id_invalid"):
        save_onboarding_answer(unknown, field="marketplace_id", value={"id": "mkt-1"},
                               source_type="provided", source_ref="form-2", expected_revision=3)
    marketplace = save_onboarding_answer(unknown, field="marketplace_id", value="mkt-2",
                                         source_type="provided", source_ref="form-2", expected_revision=3)
    assert marketplace["answers"]["marketplace_id"]["value"] == "mkt-2"


def test_contradiction_is_preserved_and_generates_resolution_question():
    current = session()
    current = save_onboarding_answer(current, field="objective", value="catalog", source_type="provided", source_ref="form-1", expected_revision=1)
    current = save_onboarding_answer(current, field="objective", value="ads", source_type="observed", source_ref="report-1", expected_revision=2)
    questions = next_onboarding_questions(current)
    assert current["status"] == "waiting_data"
    assert any(question["purpose"] == "resolve_contradiction" for question in questions["questions"])


def test_questions_skip_known_fields_and_request_only_missing():
    current = session()
    current = save_onboarding_answer(current, field="objective", value="catalog", source_type="provided", source_ref="form-1", expected_revision=1)
    result = next_onboarding_questions(current)
    fields = {question["field"] for question in result["questions"]}
    assert "objective" not in fields and {"products", "sources"}.issubset(fields)
    assert result["question_ids"] == [f"missing:{question['field']}" for question in result["questions"]]


def test_product_mapping_preserves_context_identity_and_source():
    current = session()
    result = add_onboarding_product(current, product={"product_id": "p-1", "asin": "B1", "sku": "S1", "source_ref": "import-1"}, expected_revision=1)
    assert result["products"][0]["sku"] == "S1" and result["products"][0]["source_ref"] == "import-1"
    assert result["products"][0]["context"] == current["context"]
    with pytest.raises(OnboardingError, match="product_context_mismatch"):
        add_onboarding_product(current, product={"product_id": "p-2", "account_id": "other", "source_ref": "x"}, expected_revision=1)
    with pytest.raises(OnboardingError, match="product_context_mismatch"):
        add_onboarding_product(current, product={"product_id": "p-3", "marketplace_id": "other", "source_ref": "x"}, expected_revision=1)


def test_source_mapping_rejects_foreign_context_and_preserves_scope():
    current = session()
    with pytest.raises(OnboardingError, match="source_context_mismatch"):
        add_onboarding_source(current, source={"source_ref": "foreign", "mode": "imported",
                                                "operation_id": "other"}, expected_revision=1)
    mapped = add_onboarding_source(current, source={"source_ref": "same", "mode": "observed"}, expected_revision=1)
    assert mapped["sources"][0]["context"] == current["context"]


def test_diagnostic_waits_for_missing_data_and_access_with_assisted_alternative():
    current = session()
    waiting = prepare_diagnostic(current, command_id="cmd-1", access_available=True)
    assert waiting["status"] == "waiting_data" and waiting["tasks_created"] is False
    assert set(waiting["blocking_reasons"]) == set(waiting["missing_data"])
    assisted = prepare_diagnostic(complete_session(), command_id="cmd-2", access_available=False)
    assert assisted["status"] == "waiting_data" and assisted["alternative"] == "assisted_import"
    assert assisted["blocking_reasons"] == ["source_access"]


def test_complete_dossier_prepares_diagnostic_without_external_changes():
    result = prepare_diagnostic(complete_session(), command_id="cmd-1", access_available=True)
    assert result["status"] == "ready_to_start"
    assert result["blocking_reasons"] == []
    assert result["tasks_created"] is False and result["external_mutation"] == "not_executed"


def test_revision_conflict_and_invalid_source_are_stable():
    current = session()
    with pytest.raises(OnboardingError, match="session_revision_conflict"):
        save_onboarding_answer(current, field="objective", value="x", source_type="provided", source_ref="f", expected_revision=2)
    with pytest.raises(OnboardingError, match="source_type_invalid"):
        save_onboarding_answer(current, field="objective", value="x", source_type="guess", source_ref="f", expected_revision=1)


def test_source_mapping_is_versioned_and_idempotent_without_direct_session_mutation():
    current = session()
    mapped = add_onboarding_source(current, source={"source_ref": "report-1", "mode": "observed", "label": "Health report"},
                                    expected_revision=1)
    assert mapped["revision"] == 2 and mapped["sources"][0]["source_ref"] == "report-1"
    repeated = add_onboarding_source(mapped, source={"source_ref": "report-1", "mode": "observed"}, expected_revision=2)
    assert repeated == mapped
    with pytest.raises(OnboardingError, match="source_conflict"):
        add_onboarding_source(mapped, source={"source_ref": "report-1", "mode": "provided"}, expected_revision=2)


def test_contradiction_resolution_selects_cited_source_and_clears_question():
    current = session()
    current = save_onboarding_answer(current, field="objective", value="catalog", source_type="provided",
                                      source_ref="form-1", expected_revision=1)
    current = save_onboarding_answer(current, field="objective", value="ads", source_type="observed",
                                      source_ref="report-1", expected_revision=2)
    resolved = resolve_onboarding_contradiction(current, field="objective", value="catalog", source_type="provided",
                                                 source_ref="form-1", expected_revision=3)
    assert resolved["status"] == "waiting_data"  # other onboarding fields are still missing.
    assert resolved["contradictions"] == [] and resolved["answers"]["objective"]["value"] == "catalog"
    assert resolved["resolution_history"][0]["source_ref"] == "form-1"
    assert not any(question["purpose"] == "resolve_contradiction" for question in next_onboarding_questions(resolved)["questions"])


def test_adaptive_questions_have_stable_ids_for_contradictions_and_missing_data():
    current = save_onboarding_answer(session(), field="objective", value="catalog", source_type="provided",
                                     source_ref="form-1", expected_revision=1)
    current = save_onboarding_answer(current, field="objective", value="ads", source_type="observed",
                                     source_ref="report-1", expected_revision=2)
    result = next_onboarding_questions(current)
    contradiction = next(question for question in result["questions"]
                         if question["purpose"] == "resolve_contradiction")
    assert contradiction["question_id"] == "resolve:objective"
    assert result["question_ids"] == [question["question_id"] for question in result["questions"]]
    assert len(result["question_ids"]) == len(set(result["question_ids"]))


def test_contradiction_resolution_rejects_uncited_source_and_stale_revision():
    current = save_onboarding_answer(session(), field="objective", value="catalog", source_type="provided",
                                     source_ref="form-1", expected_revision=1)
    current = save_onboarding_answer(current, field="objective", value="ads", source_type="observed",
                                     source_ref="report-1", expected_revision=2)
    with pytest.raises(OnboardingError, match="source_not_in_contradiction"):
        resolve_onboarding_contradiction(current, field="objective", value="x", source_type="provided",
                                         source_ref="other", expected_revision=3)
    with pytest.raises(OnboardingError, match="session_revision_conflict"):
        resolve_onboarding_contradiction(current, field="objective", value="catalog", source_type="provided",
                                         source_ref="form-1", expected_revision=2)


def test_diagnostic_preparation_receipt_replays_idempotently_without_creating_tasks():
    current = complete_session()
    prepared = prepare_diagnostic(current, command_id="cmd-replay", access_available=True)
    assert prepared["deduplicated"] is False
    recorded = record_diagnostic_preparation(current, prepared=prepared, expected_revision=3)
    assert recorded["revision"] == 4 and recorded["diagnostic_commands"][0]["command_id"] == "cmd-replay"
    replay = prepare_diagnostic(recorded, command_id="cmd-replay", access_available=False)
    assert replay["deduplicated"] is True and replay["status"] == "ready_to_start"
    assert replay["tasks_created"] is False
    repeated_record = record_diagnostic_preparation(recorded, prepared=replay, expected_revision=4)
    assert repeated_record == recorded


def test_diagnostic_preparation_rejects_stale_or_foreign_receipts():
    current = complete_session()
    prepared = prepare_diagnostic(current, command_id="cmd-1", access_available=True)
    with pytest.raises(OnboardingError, match="session_revision_conflict"):
        record_diagnostic_preparation(current, prepared=prepared, expected_revision=1)
    foreign = dict(prepared, context={"operation_id": "other", "account_id": "acct-1", "marketplace_id": "mkt-1"})
    with pytest.raises(OnboardingError, match="diagnostic_context_mismatch"):
        record_diagnostic_preparation(current, prepared=foreign, expected_revision=3)


def test_strict_diagnostic_receipt_replay_rejects_payload_conflicts():
    current = complete_session()
    prepared = prepare_diagnostic(current, command_id="cmd-strict", access_available=True)
    recorded = record_diagnostic_preparation(current, prepared=prepared, expected_revision=3,
                                             strict_payload=True)
    repeated = record_diagnostic_preparation(recorded, prepared=prepared, expected_revision=4,
                                             strict_payload=True)
    assert repeated == recorded
    conflict = dict(prepared, missing_data=["source_access"])
    with pytest.raises(OnboardingError, match="diagnostic_payload_conflict"):
        record_diagnostic_preparation(recorded, prepared=conflict, expected_revision=4,
                                      strict_payload=True)
    with pytest.raises(OnboardingError, match="strict_payload_invalid"):
        record_diagnostic_preparation(current, prepared=prepared, expected_revision=3,
                                      strict_payload="yes")
