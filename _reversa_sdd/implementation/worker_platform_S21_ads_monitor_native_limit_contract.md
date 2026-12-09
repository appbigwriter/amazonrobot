# Worker Platform — S21 Ads monitor native-limit contract

## Story / outcome

- Extended the reusable `monitor_ads_budget` contract with optional
  `native_limit_verified` input.
- When explicitly false, fresh spend remains `status=current` but the monitor
  carries `native_limit_unverified`, sets `increase_blocked=true` and keeps the
  review containment path. This separates data freshness from billing-limit
  guarantee.
- Persisted-envelope monitoring passes the server-side verification flag into
  the pure monitor. Existing operator-input calls remain backward-compatible
  when the capability is not supplied; the persisted path remains fail-closed.
- Invalid non-boolean capability input is rejected. No external Ads mutation is
  performed.

## Files

- `src/team_amazon/ads_monitoring.py`
- `src/team_amazon/api_service.py`
- `tests/test_ads_monitoring.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_monitor_native_limit_contract.md`

## Verification

- `python -m pytest -q tests/test_ads_monitoring.py tests/test_ads_monitoring_api.py tests/test_ads_unverified_envelope_api.py` — **15 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` — passed.
- `git diff --check` — passed.

## Pending / limits

- `native_limit_verified` is an explicit capability assertion supplied by the
  authorized persisted envelope; this contract does not verify Amazon billing
  limits itself.
