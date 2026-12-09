# Worker Platform — S21 Ads native-limit guard

## Story / outcome

- Closed the remaining fail-open path for SPEC-46/US-46-04 continuous Ads
  exposure. A fresh observation with `native_limit_verified=false` remains
  visible as `monitoring_status=current`, but it now has
  `increase_blocked=true`, `risk_reasons=["native_limit_unverified"]` and the
  configured review containment.
- The same guard is applied by the HTTP Ads exposure preview even when the
  persisted envelope is selected over conflicting client values.
- Future observations remain rejected by the prior guard in the same persistence
  path.
- No Amazon, Ads provider or Supabase mutation was performed.

## Files

- `src/team_amazon/persistence.py` — persisted envelope read/update risk flags.
- `src/team_amazon/api_service.py` — preview fail-closed freshness guard.
- `tests/test_budget_persistence.py` — PostgreSQL current-but-unverified case.
- `tests/test_ads_unverified_envelope_api.py` — HTTP persisted-envelope case.

## Verification

- `python -m pytest -q tests/test_ads_unverified_envelope_api.py tests/test_exposure_api.py tests/test_ads_monitoring_api.py` — **7 passed**.
- `python -m pytest -q tests/test_budget_persistence.py::test_budget_reservation_is_atomic_idempotent_and_unknown_is_retained tests/test_budget_persistence.py::test_budget_observation_rejects_future_reading_fail_closed tests/test_budget_api.py` — **3 passed**.
- FastAPI asyncio deprecation warnings only.
- `git diff --check` passed before commit.

## Pending / limits

- Native-limit verification remains an external capability. The local contract
  deliberately reports risk and blocks increases; it does not claim a billing
  ceiling or pause an external campaign.
