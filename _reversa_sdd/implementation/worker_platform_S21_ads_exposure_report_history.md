# Worker Platform — S21 Ads exposure report history

## Story / outcome

- Added a read-only, context-authorized `GET /api/ads/exposure/reports/history`
  endpoint for aggregate Ads exposure reports.
- Report audit metadata now retains only report ID, period, currency, coverage
  and campaign count. The history read model is paginated and excludes campaign
  rows, source refs and raw payloads.
- Cursor validation and authorization denial are covered. The endpoint never
  re-fetches Ads data and performs no external mutation.

## Files

- `src/team_amazon/api.py` — period-safe report audit metadata and route.
- `src/team_amazon/api_service.py` — redacted audit-derived history method.
- `tests/test_ads_exposure_report_api.py` — report creation/history,
  pagination, cursor and foreign-scope contracts.
- `_reversa_sdd/implementation/worker_platform_S21_ads_exposure_report_history.md`

## Verification

- `python -m pytest -q tests/test_ads_exposure_report_api.py` — **4 passed**;
  FastAPI asyncio deprecation warnings only.
- `python -m pytest -q tests/test_ads_exposure_report_api.py tests/test_exposure_api.py` — **7 passed**.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- History is audit-derived; report payloads are not persisted as a separate
  campaign dataset and no external Ads source is queried.
