# Worker Platform — S20/S24 cursor regression

## Scope

Regression after separating history-read audit object types. The run covers
Custom readiness history/cursors, Ads exposure history, notification delivery
history and pure/API filters, and export metadata/listing contracts.

## Verification

```text
python -m pytest -q tests/test_custom_api.py tests/test_exposure_api.py tests/test_ads_history_api.py tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notifications.py tests/test_report_export_metadata.py tests/test_report_exports.py
```

Result: `24 passed` (714 framework deprecation warnings) in 5.04s.

`compileall` and `git diff --check` were already clean for the preceding
cursor-isolation commit. No external Amazon/Supabase mutation was performed.
