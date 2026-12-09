# Worker Platform — S21 Ads monitor history

## Story / outcome

- Limited Ads test history now includes a redacted monitor view: status,
  policy revision, risk reasons, increase-blocked flag and containment.
- The response still excludes raw monitor values, metrics, budget payloads and
  complete stop-evaluation objects. Missing monitor metadata is represented by
  null/empty safe fields rather than inferred success.
- Existing stop-rule, budget provenance, pagination and context isolation
  contracts remain unchanged.

## Files

- `src/team_amazon/api_service.py`
- `tests/test_ads_history_api.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_monitor_history.md`

## Verification

- `python -m pytest -q tests/test_ads_history_api.py tests/test_ads_limited_history_api.py` — **2 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- The history is an audit-derived read model; it does not re-run monitoring or
  execute containment on an external Ads provider.
