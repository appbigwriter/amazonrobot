"""Regression tests for the review corrections (docs/CORRECOES_IA_ESPECIALISTAS.md).

Inputs come from ``fixtures/specialists_domain.json`` (provenance=fixture) plus
local sentinel values; no test reads a real Amazon source.
"""

import copy
import json
from pathlib import Path

import pytest

from app.agents import AccountHealthAgent, CatalogAgent, ContentAgent, MarketAgent

FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "specialists_domain.json").read_text(encoding="utf-8"))
SCOPE = FIXTURES["scope"]
OTHER_ACCOUNT = "acct-sentinel-other"
OTHER_MARKET = "A1SENTINELMKT"


def payload(name, scope=None, **overrides):
    body = copy.deepcopy(FIXTURES[name])
    body.update(overrides)
    return {"scope": copy.deepcopy(scope or SCOPE), **body}


# --- US-29-02: out-of-scope market records are filtered before any copy ----

OUT_OF_SCOPE = {
    "account": {"account_id": OTHER_ACCOUNT},
    "marketplace": {"marketplace_id": OTHER_MARKET},
    "both": {"account_id": OTHER_ACCOUNT, "marketplace_id": OTHER_MARKET},
}


@pytest.mark.parametrize("kind", sorted(OUT_OF_SCOPE))
def test_us_29_02_out_of_scope_records_leave_no_trace(kind):
    tag = OUT_OF_SCOPE[kind]
    body = payload("market")
    body["alternatives"].append({"id": "alt-SENTINEL", "price": 777.77, "shipping": 66.66, "currency": "USD",
                                 "observed_at": "2026-11-21", "provenance": "fixture", **tag})
    body["search_terms"].append({"term": "sentinel term", "need": "sentinel-need", "attributes": ["ceramic"],
                                 "source": "sentinel-source", "observed_at": "2026-11-20", **tag})
    body["opportunities"].append({"id": "op-SENTINEL", "hypothesis": "sentinel hypothesis", "need": "gift",
                                  "evidence_refs": ["sentinel-ref"], "expected_benefit": "x", "next_owner": "ads", **tag})
    result = MarketAgent().discover(body)
    dumped = json.dumps(result.to_dict())
    for sentinel in ("SENTINEL", "sentinel", "777.77", "66.66", OTHER_ACCOUNT, OTHER_MARKET):
        assert sentinel not in dumped
    reason = "account_scope_mismatch" if kind != "marketplace" else "marketplace_scope_mismatch"
    assert {item["collection"] for item in result.metadata["rejected_records"]} == {"alternatives", "search_terms", "opportunities"}
    assert all(item["reason"] == reason for item in result.metadata["rejected_records"])
    # Valid rows still appear, keep provenance and drive the comparison.
    comparison = result.metadata["comparison"]
    assert [item["id"] for item in result.metadata["alternatives"]] == ["alt-1", "alt-2", "alt-3"]
    assert all(item["provenance"] == "fixture" for item in result.metadata["alternatives"])
    assert comparison["delivered_price_range"] == [17.5, 26.5] and comparison["sample_size"] == 3
    assert result.metadata["briefing"]["alternatives"] == ["alt-1", "alt-2", "alt-3"]


# --- US-27-04: resolution is bound to the notice, scope, source and time ---

LATER = {"source": "assisted-import-2026-12-09", "observed_at": "2026-12-09T08:00:00Z",
         "notices": [{"id": "N-DOC-1", "state": "resolved"}]}


def later(**overrides):
    state = copy.deepcopy(LATER)
    state.update(overrides)
    return state


def doc_outcome(result):
    return next(item for item in result.metadata["verification"]["outcomes"] if item["notice_id"] == "N-DOC-1")


def test_us_27_04_later_scoped_sourced_observation_resolves():
    outcome = doc_outcome(AccountHealthAgent().analyze(payload("account_health", later_state=later())))
    assert outcome["status"] == "resolved_confirmed" and outcome["source"] == "assisted-import-2026-12-09"


def test_us_27_04_offsets_are_compared_as_instants():
    # 2026-12-01T06:30-03:00 is 09:30Z, after the 09:00Z notice.
    after = doc_outcome(AccountHealthAgent().analyze(payload("account_health", later_state=later(observed_at="2026-12-01T06:30:00-03:00"))))
    assert after["status"] == "resolved_confirmed"
    # 2026-12-01T05:30-03:00 is 08:30Z, before the notice.
    before = doc_outcome(AccountHealthAgent().analyze(payload("account_health", later_state=later(observed_at="2026-12-01T05:30:00-03:00"))))
    assert before["status"] == "verifying" and before["reason"] == "resolution_not_after_notice"


@pytest.mark.parametrize("observed_at,reason", [
    ("2026-11-30T09:00:00Z", "resolution_not_after_notice"),
    ("2026-12-01T09:00:00Z", "resolution_not_after_notice"),
    (None, "resolution_time_missing"),
    ("not-a-date", "resolution_time_invalid"),
    ("2026-12-09T08:00:00", "resolution_time_without_timezone"),
])
def test_us_27_04_earlier_equal_missing_or_invalid_time_does_not_resolve(observed_at, reason):
    outcome = doc_outcome(AccountHealthAgent().analyze(payload("account_health", later_state=later(observed_at=observed_at))))
    assert outcome["status"] == "verifying" and outcome["reason"] == reason


def test_us_27_04_source_is_required():
    outcome = doc_outcome(AccountHealthAgent().analyze(payload("account_health", later_state=later(source=None))))
    assert outcome["status"] == "verifying" and outcome["reason"] == "resolution_source_missing"


def test_us_27_04_same_id_in_other_account_or_marketplace_does_not_resolve():
    other_account = later(notices=[{"id": "N-DOC-1", "state": "resolved", "account_id": OTHER_ACCOUNT}])
    outcome = doc_outcome(AccountHealthAgent().analyze(payload("account_health", later_state=other_account)))
    assert outcome["status"] == "verifying" and outcome["reason"] == "notice_not_observed_in_later_state"
    other_market = later(marketplace_id=OTHER_MARKET)
    outcome = doc_outcome(AccountHealthAgent().analyze(payload("account_health", later_state=other_market)))
    assert outcome["status"] == "verifying" and outcome["reason"] == "later_state_scope_mismatch"


def test_us_27_04_notice_missing_from_next_read_is_not_resolved():
    result = AccountHealthAgent().analyze(payload("account_health", later_state=later(notices=[]), conclusion_requested=True))
    assert doc_outcome(result)["status"] == "verifying"
    assert result.metadata["verification"]["case_state"] != "resolved"
    assert any(f.code == "conclusion-blocked" for f in result.findings)


# --- US-28-04: readback is bound to context, product, change and time ------

VALID_READBACK = {"source": "listings-readback:fixture", "product_id": "prod-mug-1",
                  "observed_at": "2026-12-03T10:00:00Z", "fields": {"item_weight": 0.4, "capacity_ml": 350}}


def check(**overrides):
    body = payload("catalog", submission_status="accepted", submitted_at="2026-12-02T10:00:00Z")
    body.update(overrides)
    return CatalogAgent().inspect(body).metadata["result_check"]


def readback(**overrides):
    value = copy.deepcopy(VALID_READBACK)
    value.update(overrides)
    return {key: item for key, item in value.items() if item is not None}


def test_us_28_04_accepted_submission_waits_and_valid_readback_confirms():
    assert check()["status"] == "submitted_unconfirmed"
    confirmed = check(readback=readback())
    assert confirmed["status"] == "confirmed" and confirmed["blockers"] == []
    assert {item["field"] for item in confirmed["fields"]} == {"item_weight", "capacity_ml"}


@pytest.mark.parametrize("overrides,blocker", [
    ({"product_id": "prod-other"}, "readback_product_mismatch"),
    ({"product_id": None}, "readback_product_mismatch"),
    ({"account_id": OTHER_ACCOUNT}, "readback_account_scope_mismatch"),
    ({"marketplace_id": OTHER_MARKET}, "readback_marketplace_scope_mismatch"),
    ({"observed_at": "2026-12-01T10:00:00Z"}, "readback_not_after_submission"),
    ({"observed_at": "2026-12-02T10:00:00Z"}, "readback_not_after_submission"),
    ({"observed_at": None}, "readback_time_missing"),
    ({"observed_at": "soon"}, "readback_time_invalid"),
    ({"source": None}, "readback_source_missing"),
    ({"proposal_ref": "catalog-other"}, "readback_change_mismatch"),
    ({"fields": {"item_weight": 0.4}}, "field_omitted:capacity_ml"),
    ({"fields": {"item_weight": 0.5, "capacity_ml": 350}}, "field_mismatch:item_weight"),
])
def test_us_28_04_unlinked_stale_or_incomplete_readback_does_not_confirm(overrides, blocker):
    result = check(readback=readback(**overrides))
    assert result["status"] == "submitted_unconfirmed" and blocker in result["blockers"]


def test_us_28_04_other_context_readback_values_are_not_echoed():
    result = CatalogAgent().inspect(payload("catalog", submitted_at="2026-12-02T10:00:00Z",
                                            readback=readback(account_id=OTHER_ACCOUNT, fields={"item_weight": 999.123})))
    assert result.metadata["result_check"]["status"] == "not_confirmed"
    assert "999.123" not in json.dumps(result.to_dict()) and OTHER_ACCOUNT not in json.dumps(result.to_dict())


def test_us_28_04_submission_time_is_required():
    result = check(submitted_at=None, readback=readback())
    assert result["status"] == "submitted_unconfirmed" and "submission_time_missing" in result["blockers"]


def test_us_28_04_omitted_field_expected_null_is_not_confirmed():
    change = {"field": "legacy_flag", "from": "x", "to": None}
    result = CatalogAgent._result_check({"product_id": "prod-mug-1", "submitted_at": "2026-12-02T10:00:00Z",
                                         "readback": readback(fields={})}, _Scope(), [change], "catalog-ref")
    assert result["status"] == "not_confirmed" and "field_omitted:legacy_flag" in result["blockers"]
    present = CatalogAgent._result_check({"product_id": "prod-mug-1", "submitted_at": "2026-12-02T10:00:00Z",
                                          "readback": readback(fields={"legacy_flag": None})}, _Scope(), [change], "catalog-ref")
    assert present["status"] == "confirmed"


class _Scope:
    account_id = SCOPE["account_id"]
    marketplace_id = SCOPE["marketplace_id"]


# --- US-30-04: version identifies the reviewed package ---------------------

TWO_PRODUCTS = {**SCOPE, "product_ids": ["prod-mug-1", "prod-mug-2"]}


def content(scope=None, **overrides):
    base = dict(product_facts={"brand": "MugCo", "name": "Red Ceramic Mug 350 ml"},
                claims=[{"id": "c-material", "text": "Made of ceramic", "field": "bullet_points", "evidence_refs": ["spec-sheet-v3"]}],
                assets=[{"id": "img-main", "type": "image", "stage": "validated", "order": 1, "objective": "main",
                         "usage_rights": True, "represents_options": ["red"], "revision": "r1", "uri": "local://img-main-r1"}])
    base.update(overrides)
    return payload("content", scope=scope or TWO_PRODUCTS, **base)


def reviewed_version():
    return ContentAgent().compose(content()).metadata["package"]["version"]


def test_us_30_04_identical_package_keeps_version_and_review():
    version = reviewed_version()
    assert ContentAgent().compose(content()).metadata["package"]["version"] == version
    again = ContentAgent().compose(content(review={"package_version": version}))
    assert again.metadata["package"]["review_state"] == "current" and again.metadata["publication_ready"] is True
    assert again.metadata["package"]["publication_status"] == "not_published"


@pytest.mark.parametrize("change", ["evidence", "product", "scope", "asset"])
def test_us_30_04_each_material_change_invalidates_review(change):
    version = reviewed_version()
    review = {"package_version": version}
    if change == "evidence":
        body = content(review=review, claims=[{"id": "c-material", "text": "Made of ceramic", "field": "bullet_points",
                                               "evidence_refs": ["supplier-note-2"]}])
    elif change == "product":
        body = content(review=review, product_id="prod-mug-2")
    elif change == "scope":
        body = content(scope={**TWO_PRODUCTS, "account_id": "acct-fixture-9"}, review=review)
    else:
        body = content(review=review, assets=[{"id": "img-main", "type": "image", "stage": "validated", "order": 1,
                                               "objective": "main", "usage_rights": True, "represents_options": ["red"],
                                               "revision": "r2", "uri": "local://img-main-r2"}])
    result = ContentAgent().compose(body)
    package = result.metadata["package"]
    assert package["version"] != version and package["review_state"] == "invalidated"
    assert result.metadata["publication_ready"] is False and "package_review" in result.missing_data
    assert package["publication_status"] == "not_published"
