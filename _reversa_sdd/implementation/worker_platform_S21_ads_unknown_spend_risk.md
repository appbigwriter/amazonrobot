# Worker Platform — S21 Ads unknown-spend risk

## Story / outcome

- Persisted budget envelope reads and observation updates now expose
  `risk_reasons=["spend_unknown"]` when no spend reading is available.
- Existing stale and native-limit risks remain additive and ordered; the
  increase block and containment behavior are unchanged.
- This makes the fail-closed state explainable without inventing zero spend or
  exposing provider payloads.

## Files

- `src/team_amazon/persistence.py`
- `tests/test_budget_persistence.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_unknown_spend_risk.md`

## Verification

- `python -m pytest -q tests/test_budget_persistence.py::test_budget_unknown_reading_exposes_spend_unknown_risk tests/test_budget_persistence.py::test_budget_reservation_is_atomic_idempotent_and_unknown_is_retained tests/test_budget_api.py` — **3 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- A missing provider reading remains unknown; this change does not synthesize a
  spend value or query an external Ads source.
