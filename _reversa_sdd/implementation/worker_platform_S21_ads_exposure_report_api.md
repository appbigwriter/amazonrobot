# Worker Platform — S21 Ads exposure report API

## Stories / outcome

- Added a read-only `POST /api/ads/exposure/report` contract for the existing
  context-bound Ads exposure aggregate.
- The authenticated marketplace determines the currency scope; a submitted
  currency mismatch is rejected fail-closed.
- Campaign context, duplicate IDs, period/currency consistency and partial
  coverage remain enforced by the existing report builder.
- Decimal totals are serialized as strings at the HTTP boundary. Audit metadata
  contains only campaign count, coverage and currency; campaign/source values
  are not copied into the audit event.
- No Amazon, Supabase or other external mutation is performed.

## Files

- `src/team_amazon/ads_exposure_report.py` — existing aggregate builder reused.
- `src/team_amazon/api_service.py` — `WorkerPlatform.ads_exposure_report` service
  method and server-derived scope/currency guard.
- `src/team_amazon/api.py` — payload, route and audit boundary.
- `tests/test_ads_exposure_report_api.py` — authentication, Decimal output,
  redacted audit, foreign campaign and currency-scope contracts.

## Verification

- `python -m pytest -q tests/test_ads_exposure_report_api.py tests/test_ads_exposure_report.py`
  — **10 passed** (FastAPI asyncio deprecation warnings only).
- Full Ads/HTTP regression suite (`python -m pytest -q` over the Ads,
  exposure, limited-test and report test files) — **94 passed** in 32.35s;
  FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` — **passed**.
- `git diff --check` — **passed**.

## Pending / limits

- The route accepts normalized campaign observations; it does not fetch Amazon
  Ads data and does not infer a causal claim.
- Persisted report storage/export remains covered by the existing generic report
  and export endpoints; this slice only exposes the bounded Ads aggregate.
