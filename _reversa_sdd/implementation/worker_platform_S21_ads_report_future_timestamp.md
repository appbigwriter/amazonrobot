# Worker Platform — S21 Ads report future timestamp guard

## Story / outcome

- Ads exposure report aggregation now rejects a validly formatted but future
  campaign `observed_at` with `observed_at_future`.
- Naive timestamps are compared as UTC; timezone-aware timestamps retain their
  instant. This aligns the report contract with the existing Ads monitor and
  persisted budget guards.
- No freshness or causal claim is inferred from accepted timestamps, and no
  external Ads mutation is performed.

## Files

- `src/team_amazon/ads_exposure_report.py`
- `tests/test_ads_exposure_report.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_report_future_timestamp.md`

## Verification

- `python -m pytest -q tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py` — **15 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- Accepted timestamps are still observations supplied by an authorized caller;
  the report does not verify provider clock or source freshness.
