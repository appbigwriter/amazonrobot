# Worker Platform — S21 Ads capability type validation

## Story / outcome

- `assess_freshness` now rejects non-boolean `native_limit_verified` values with
  `native_limit_verification_invalid`.
- This prevents textual values such as `"false"` from being treated as a
  verified capability by downstream callers. Boolean `False` continues to
  block increases explicitly while preserving fresh-data visibility.

## Files

- `src/team_amazon/exposure.py`
- `tests/test_exposure.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_native_capability_type.md`

## Verification

- `python -m pytest -q tests/test_exposure.py tests/test_exposure_api.py tests/test_exposure_history_api.py tests/test_ads_unverified_envelope_api.py` — **19 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- The capability remains an explicit local assertion; no provider-side billing
  verification is performed.
