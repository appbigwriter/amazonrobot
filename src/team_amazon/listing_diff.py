"""Versioned, evidence-bearing listing proposals (SPEC-28/30).

This layer turns a validated content package into a reviewable diff.  It does
not submit content or assume that a successful request changed Amazon state.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .listing_quality import ListingQualityError, validate_listing_package


class ListingDiffError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _text(value: Any, code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ListingDiffError(code)
    return value.strip()


def prepare_listing_proposal(package: Mapping[str, Any], *, proposal_id: str,
                             expected_base_version: str, approval_ref: str | None = None) -> dict[str, Any]:
    """Prepare a content diff with evidence and an optimistic base check."""
    if not isinstance(package, Mapping):
        raise ListingDiffError("package_required")
    proposal_id = _text(proposal_id, "proposal_id_required")
    expected_base_version = _text(expected_base_version, "expected_base_version_required")
    try:
        review = validate_listing_package(package)
    except ListingQualityError as exc:
        raise ListingDiffError(exc.code) from None
    missing = list(review["missing_data"])
    if review["base_version"] != expected_base_version:
        missing.append("base_version_revalidation")
    if not review["diff"]:
        missing.append("listing_changes")
    fields = {field["name"]: field for field in review["fields"]}
    claims_by_field: dict[str, list[str]] = {}
    for claim in review["claims"]:
        claims_by_field.setdefault(claim["field"], []).extend(claim["evidence_refs"])
    changes = []
    for diff in review["diff"]:
        field = fields.get(diff["field"], {})
        refs = list(dict.fromkeys([*field.get("claim_refs", []), *claims_by_field.get(diff["field"], [])]))
        if not refs:
            missing.append(f"evidence:{diff['field']}")
        changes.append({"field": diff["field"], "from": diff["from"], "to": diff["to"],
                        "evidence_refs": refs, "verification": "re-read same field at expected base"})
    missing = list(dict.fromkeys(missing))
    status = "blocked" if "base_version_revalidation" in missing else "waiting_data" if missing else "ready_for_review"
    return {"status": status, "proposal_id": proposal_id, "product_id": review["product_id"],
            "marketplace_id": review["marketplace_id"], "base_version": review["base_version"],
            "expected_base_version": expected_base_version, "changes": changes,
            "missing_data": missing, "approval_ref": approval_ref, "approval_required": True,
            "revision": 1, "history": [{"revision": 1, "status": status}],
            "publication_status": "not_executed", "external_publication": "not_executed"}


def verify_listing_result(proposal: Mapping[str, Any], observed: Mapping[str, Any], *,
                          observed_base_version: str) -> dict[str, Any]:
    """Compare a later read to a proposal; acceptance is not assumed from submission."""
    if not isinstance(proposal, Mapping) or not isinstance(observed, Mapping):
        raise ListingDiffError("verification_inputs_required")
    observed_base_version = _text(observed_base_version, "observed_base_version_required")
    if observed_base_version != proposal.get("expected_base_version"):
        return {"status": "stale", "reason": "base_version_changed", "verified": False,
                "proposal_id": proposal.get("proposal_id"), "external_publication": "not_executed"}
    mismatches: list[str] = []
    for change in proposal.get("changes", []):
        field = change.get("field")
        if observed.get("fields", {}).get(field) != change.get("to"):
            mismatches.append(str(field))
    if mismatches:
        return {"status": "not_confirmed", "reason": "observed_values_differ", "mismatches": mismatches,
                "verified": False, "proposal_id": proposal.get("proposal_id"), "external_publication": "not_executed"}
    return {"status": "verified", "verified": True, "proposal_id": proposal.get("proposal_id"),
            "observed_base_version": observed_base_version, "external_publication": "not_executed"}


__all__ = ["ListingDiffError", "prepare_listing_proposal", "verify_listing_result"]
