# Worker Platform — S21 Ads report period validation

## Story / outcome

- Hardened the Ads exposure report period contract to parse ISO calendar dates
  and reject invalid or reversed ranges.
- The existing normalization now returns only `from` and `to`, so arbitrary
  client metadata cannot flow into report responses or report-history audit
  metadata.
- Campaign period comparisons use the same normalized date representation.

## Files

- `src/team_amazon/ads_exposure_report.py`
- `tests/test_ads_exposure_report.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_report_period_validation.md`

## Verification

- `python -m pytest -q tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py` — **13 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- Date validation is local contract validation; it does not verify that the
  period matches an external Ads provider reporting window.
