# Worker Platform — S21 Ads exposure history provenance

## Story / outcome

- Extended the paginated Ads exposure history contract with safe provenance:
  `budget_source` and `budget_envelope_ref`.
- Operator-input previews default to `budget_source=operator_input` and a null
  envelope reference; persisted-envelope previews expose only the server-side
  envelope identifier already present in audit metadata.
- No limits, spend amounts, campaign payloads or source refs are copied into
  history items beyond the existing safe fields.
- Context authorization and pagination behavior are unchanged; no external
  mutation is performed.

## Files

- `src/team_amazon/api_service.py`
- `tests/test_exposure_api.py`
- `_reversa_sdd/implementation/worker_platform_S21_ads_exposure_history_provenance.md`

## Verification

- `python -m pytest -q tests/test_exposure_api.py tests/test_exposure_history_api.py tests/test_ads_history_api.py` — **5 passed**; FastAPI asyncio deprecation warnings only.
- Full Ads/budget/report regression suite from the preceding slice remains at
  **98 passed** before this additive history assertion.
- `compileall` and `git diff --check` run before commit.

## Pending / limits

- History remains an audit-derived read model. It does not persist a separate
  exposure snapshot or retrieve Ads provider data.
