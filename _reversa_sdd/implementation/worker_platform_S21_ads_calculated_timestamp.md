# Worker Platform — S21 Ads calculated timestamp guard

## Story / outcome

- Envelope snapshots now validate `calculated_at` as an ISO timestamp and reject
  future values with `calculated_at_future`.
- Naive timestamps are interpreted as UTC for the comparison; accepted values
  remain textual at the response boundary.
- This prevents operator-input Ads previews from presenting a future calculation
  as current. It does not infer provider freshness or perform containment.

## Files

- `src/team_amazon/exposure.py`
- `tests/test_exposure.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_calculated_timestamp.md`

## Verification

- `python -m pytest -q tests/test_exposure.py tests/test_exposure_api.py tests/test_exposure_history_api.py` — **16 passed**; FastAPI asyncio deprecation warnings only.
- `python -m compileall -q src app tests` and `git diff --check` run before
  commit.

## Pending / limits

- Timestamp validation is local safety validation; source freshness still comes
  from the explicit spend age/tolerance fields.
