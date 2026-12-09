# Worker Platform — history PostgreSQL regression

## Scope

Combined regression for the scoped Custom readiness history, Ads exposure
history, notification delivery API, report export API and persistence
pagination/isolation paths.

## Verification

```text
python -m pytest -q tests/test_custom_history_api.py tests/test_exposure_history_api.py tests/test_notification_api.py tests/test_report_export_api.py tests/test_persistence.py
```

Result: `7 passed` in 40.00s (510 framework deprecation warnings). No external
Amazon operation was performed; database fixtures target only
`custom_amazonrobot` and clean generated contexts.
