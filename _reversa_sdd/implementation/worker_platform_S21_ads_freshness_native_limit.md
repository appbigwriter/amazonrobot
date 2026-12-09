# Worker Platform — S21 Ads freshness native-limit guard

## Story / outcome

- The reusable `assess_freshness` contract now treats
  `native_limit_verified=false` as an explicit increase blocker.
- Fresh observations remain `status=current` and retain calculated exposure for
  visibility, while returning `increase_blocked=true`,
  `native_limit_unverified` and `review_policy` containment.
- Stale/policy-unknown conditions retain their prior behavior and continue to
  hide available exposure from the freshness result.
- No external Ads mutation is performed.

## Files

- `src/team_amazon/exposure.py`
- `tests/test_exposure.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_freshness_native_limit.md`

## Verification

- `python -m pytest -q tests/test_exposure.py tests/test_exposure_api.py tests/test_exposure_history_api.py tests/test_ads_unverified_envelope_api.py` — **18 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- Native limit verification remains an explicit capability input; the local
  contract does not claim an external billing ceiling.
