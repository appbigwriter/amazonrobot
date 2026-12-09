# Worker Platform — S21 Ads future budget observation guard

## Story / outcome

- Hardened the persisted ContinuousBudgetPolicy path behind
  `save_budget_envelope` and `update_budget_observation`.
- Future `observed_spend_at` values are rejected with
  `observed_spend_at_future`; naive datetimes are normalized to UTC before the
  check and write.
- This prevents a future-dated Ads reading from appearing current with zero age
  and accidentally allowing an exposure increase.
- The change is scoped to `custom_amazonrobot` persistence. No Amazon, Ads
  provider, Supabase or external write was performed.

## Files

- `src/team_amazon/persistence.py`
- `tests/test_budget_persistence.py`

## Verification

- `python -m pytest -q tests/test_budget_persistence.py::test_budget_observation_rejects_future_reading_fail_closed tests/test_budget_persistence.py::test_budget_reservation_is_atomic_idempotent_and_unknown_is_retained tests/test_budget_api.py`
  — **3 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending

- Existing historical rows with future timestamps are not rewritten
  automatically; reads remain conservative through their stored status and
  current envelope policy. A separate data-quality remediation would require
  explicit operator authorization.
