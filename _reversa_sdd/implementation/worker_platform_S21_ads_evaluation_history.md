# Worker Platform — S21 Ads evaluation history

## Story / outcome

- Limited Ads test history now includes the redacted evaluation summary:
  `evaluation_result`, `evaluation_decision`, `evaluation_missing_data` and
  `causal_claim`.
- This makes inconclusive/favorable/unfavorable outcomes and their limitations
  visible while excluding sample counts, decision-rule payloads, raw metrics and
  evidence contents.
- Existing monitor/stop-rule summaries, budget provenance, pagination and
  context authorization remain intact.

## Files

- `src/team_amazon/api_service.py`
- `tests/test_ads_history_api.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_evaluation_history.md`

## Verification

- `python -m pytest -q tests/test_ads_history_api.py tests/test_ads_limited_history_api.py` — **2 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- `causal_claim` remains the persisted experiment contract flag; this history
  endpoint does not infer causality or fetch external Ads attribution.
