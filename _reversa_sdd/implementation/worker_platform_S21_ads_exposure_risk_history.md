# Worker Platform — S21 Ads exposure risk history

## Story / outcome

- Exposure preview audit events now preserve the safe `risk_reasons` list.
- Paginated exposure history returns those reasons alongside the existing
  blocked/containment state, making stale spend, policy changes and
  `native_limit_unverified` explainable without exposing raw campaign or budget
  payloads.
- Missing/legacy metadata is normalized to an empty list; operator-input and
  persisted-envelope provenance remain available.
- No external mutation was performed.

## Files

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_exposure_api.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_exposure_risk_history.md`

## Verification

- `python -m pytest -q tests/test_exposure_api.py tests/test_exposure_history_api.py tests/test_ads_history_api.py` — **5 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` — passed.
- `git diff --check` — passed.

## Pending / limits

- Risk history is audit-derived and does not claim provider-side billing
  guarantees or perform campaign containment.
