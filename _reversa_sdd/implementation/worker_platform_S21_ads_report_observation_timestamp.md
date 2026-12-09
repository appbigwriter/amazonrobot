# Worker Platform — S21 Ads report observation timestamp

## Story / outcome

- Ads exposure report campaigns now validate optional `observed_at` values as
  ISO timestamps before aggregation.
- Invalid or blank timestamps fail with `observed_at_invalid`; valid values are
  normalized by trimming whitespace while preserving the submitted instant
  representation.
- The report remains observational only: timestamp syntax does not imply data
  freshness, attribution or a billing guarantee.

## Files

- `src/team_amazon/ads_exposure_report.py`
- `tests/test_ads_exposure_report.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_report_observation_timestamp.md`

## Verification

- `python -m pytest -q tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py` — **14 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- The report does not determine whether an observation is stale; freshness and
  containment remain in the budget/exposure monitoring contracts.
