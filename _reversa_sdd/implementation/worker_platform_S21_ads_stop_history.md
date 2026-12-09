# Worker Platform — S21 Ads stop-rule history

## Story / outcome

- Limited Ads test history now exposes a redacted stop-rule explanation:
  `stop_status`, `stop_triggered` and `stop_missing_data`.
- The timeline still excludes raw `metrics`, `budget` and the complete
  `stop_evaluation` payload. Values are copied only when they are string rule or
  missing-data codes.
- Existing pagination, context authorization, budget provenance and external
  mutation behavior are unchanged.

## Files

- `src/team_amazon/api_service.py`
- `tests/test_ads_history_api.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_stop_history.md`

## Verification

- `python -m pytest -q tests/test_ads_history_api.py tests/test_ads_limited_history_api.py` — **2 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- History remains an audit-derived read model and does not execute stop rules or
  pause an external campaign.
