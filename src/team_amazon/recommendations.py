"""Provider-independent readiness recommendations.

This module is intentionally pure: it consumes facts supplied by an importer
or fixture and emits reviewable recommendations. It never enrolls a program,
creates a campaign, changes Ads or calls a remote API.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from numbers import Real
from typing import Any, Iterable, Literal, Mapping, Sequence


RecommendationStatus = Literal["pending", "eligible_for_review", "not_recommended"]


@dataclass(frozen=True)
class Recommendation:
    area: Literal["ads", "custom", "program"]
    status: RecommendationStatus
    rationale: tuple[str, ...] = ()
    blockers: tuple[str, ...] = ()
    required_evidence: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    next_step: str = "review recommendation"
    side_effects: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _tuple(values: Iterable[Any] | None) -> tuple[str, ...]:
    return tuple(dict.fromkeys(str(value) for value in (values or ()) if value not in (None, "")))


def _evidence(snapshot: Mapping[str, Any], *extra: Any) -> tuple[str, ...]:
    refs: list[Any] = list(snapshot.get("evidence_refs") or snapshot.get("evidence") or ())
    for value in extra:
        if isinstance(value, (list, tuple, set)):
            refs.extend(value)
        elif value not in (None, ""):
            refs.append(value)
    return _tuple(refs)


def _finite_number(value: Any) -> float | None:
    """Accept only finite numeric facts; strings and booleans are not facts."""
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _product_gates(snapshot: Mapping[str, Any], costs: Mapping[str, Any] | None) -> tuple[list[str], list[str], list[str]]:
    """Return (blockers, required evidence, rationale) for shared product gates."""
    blockers: list[str] = []
    required: list[str] = []
    rationale: list[str] = []

    if "inventory" not in snapshot and "stock" not in snapshot:
        required.append("inventory_snapshot")
    else:
        inventory = snapshot.get("inventory", snapshot.get("stock"))
        if inventory is None:
            required.append("inventory_snapshot")
        elif isinstance(inventory, Mapping):
            value = inventory.get("value", inventory.get("quantity"))
            if value is None or not inventory.get("unit") or not inventory.get("period"):
                required.append("inventory_unit_and_period")
            elif _finite_number(value) is None:
                required.append("inventory_value")
            elif _finite_number(value) <= 0:
                blockers.append("inventory_unavailable")
                rationale.append("inventory is zero or unavailable for fulfillment")
        else:
            value = _finite_number(inventory)
            if value is None:
                required.append("inventory_value")
            elif value <= 0:
                blockers.append("inventory_unavailable")
                rationale.append("inventory is zero or unavailable for fulfillment")

    if "buyable" not in snapshot:
        required.append("buyable_snapshot")
    elif snapshot.get("buyable") is None:
        required.append("buyable_snapshot")
    elif not isinstance(snapshot.get("buyable"), bool):
        required.append("buyable_snapshot")
    elif snapshot.get("buyable") is False:
        blockers.append("not_buyable")
        rationale.append("listing is not currently buyable")

    if "listing_complete" not in snapshot:
        required.append("listing_completeness_check")
    elif not isinstance(snapshot.get("listing_complete"), bool):
        required.append("listing_completeness_check")
    elif snapshot.get("listing_complete") is False:
        blockers.append("listing_incomplete")
        rationale.append("required listing fields are incomplete")
    if snapshot.get("listing_issues"):
        blockers.append("listing_issues")
        rationale.append("listing snapshot contains unresolved issues")

    if costs is None:
        required.append("financial_inputs")
    elif not isinstance(costs, Mapping):
        required.append("financial_inputs")
    else:
        required_costs = ("price", "unit_cost", "fees")
        for key in required_costs:
            if costs.get(key) is None or _finite_number(costs.get(key)) is None:
                required.append(f"cost_{key}")
        currencies = {costs.get("currency"), costs.get("cost_currency", costs.get("currency"))} - {None, ""}
        if len(currencies) > 1:
            required.append("currency_compatibility")
        if not any(f"cost_{key}" in required for key in required_costs) and not (len(currencies) > 1):
            margin = _finite_number(costs["price"]) - _finite_number(costs["unit_cost"]) - _finite_number(costs["fees"])
            if margin <= 0:
                blockers.append("non_positive_contribution")
                rationale.append("supplied costs do not leave a positive contribution")
            else:
                rationale.append("supplied costs leave a positive contribution before acquisition spend")
    return blockers, list(dict.fromkeys(required)), rationale


def recommend_ads(product_snapshot: Mapping[str, Any], metrics: Mapping[str, Any] | None = None,
                  costs: Mapping[str, Any] | None = None) -> Recommendation:
    blockers, required, rationale = _product_gates(product_snapshot, costs)
    metrics = metrics or {}
    if metrics.get("aptitude") is False:
        blockers.append("aptitude_not_confirmed")
        rationale.append("account or product aptitude was not confirmed")
    elif metrics.get("aptitude") is not True:
        required.append("aptitude_evidence")
    if metrics.get("capacity") is False:
        blockers.append("capacity_unavailable")
    elif metrics.get("capacity") is not True:
        required.append("capacity_evidence")
    if blockers:
        status: RecommendationStatus = "not_recommended"
    elif required:
        status = "pending"
        rationale.append("readiness cannot be confirmed from supplied facts")
    else:
        status = "eligible_for_review"
        rationale.append("all supplied acquisition gates are present")
    return Recommendation("ads", status, _tuple(rationale), _tuple(blockers), _tuple(required), _evidence(product_snapshot, metrics.get("evidence_refs")))


def recommend_custom(product_snapshot: Mapping[str, Any], personalization_need: bool | None,
                     costs: Mapping[str, Any] | None = None, *, eligibility: str | None = None) -> Recommendation:
    blockers, required, rationale = _product_gates(product_snapshot, costs)
    if not isinstance(personalization_need, bool):
        required.append("personalization_need")
    elif personalization_need is False:
        blockers.append("personalization_not_needed")
        rationale.append("no supplied requirement for personalization")
    else:
        rationale.append("personalization requirement supplied")
    if eligibility is None or eligibility == "unknown":
        required.append("custom_local_eligibility")
    elif eligibility == "not_eligible":
        blockers.append("custom_not_eligible")
        rationale.append("account is known to be ineligible for the local Custom program")
    elif eligibility == "confirmed":
        rationale.append("local Custom eligibility supplied")
    if blockers:
        status: RecommendationStatus = "not_recommended"
    elif required:
        status = "pending"
    else:
        status = "eligible_for_review"
    return Recommendation("custom", status, _tuple(rationale), _tuple(blockers), _tuple(required), _evidence(product_snapshot))


def recommend_program(program: Mapping[str, Any], product_snapshot: Mapping[str, Any],
                      costs: Mapping[str, Any] | None = None) -> Recommendation:
    blockers, required, rationale = _product_gates(product_snapshot, costs)
    if not program.get("name"):
        required.append("program_identity")
    eligibility = program.get("eligibility", "unknown")
    if eligibility in (None, "unknown", "pending"):
        required.append("program_local_eligibility")
    elif eligibility == "not_eligible":
        blockers.append("program_not_eligible")
    elif eligibility == "confirmed":
        rationale.append("program eligibility supplied for this context")
    else:
        required.append("program_local_eligibility")
    if program.get("local_available") is False:
        blockers.append("program_not_available_in_context")
    if program.get("costs_validated") is not True:
        required.append("program_costs")
    if blockers:
        status: RecommendationStatus = "not_recommended"
    elif required:
        status = "pending"
    else:
        status = "eligible_for_review"
    return Recommendation("program", status, _tuple(rationale), _tuple(blockers), _tuple(required),
                          _evidence(product_snapshot, program.get("evidence_refs")))


def recommend(product_snapshot: Mapping[str, Any], *, metrics: Mapping[str, Any] | None = None,
              costs: Mapping[str, Any] | None = None, personalization_need: bool | None = None,
              custom_eligibility: str | None = None, programs: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Return review-only recommendations for the supplied product facts."""
    recommendations = [recommend_ads(product_snapshot, metrics, costs),
                       recommend_custom(product_snapshot, personalization_need, costs, eligibility=custom_eligibility)]
    recommendations.extend(recommend_program(program, product_snapshot, costs) for program in programs)
    return {
        "recommendations": [item.to_dict() for item in recommendations],
        "status": "pending" if any(item.status == "pending" for item in recommendations) else (
            "not_recommended" if all(item.status == "not_recommended" for item in recommendations) else "eligible_for_review"),
        "side_effects": [],
        "enrollment_requested": False,
        "ads_mutation_requested": False,
    }


__all__ = ["Recommendation", "RecommendationStatus", "recommend", "recommend_ads", "recommend_custom", "recommend_program"]
