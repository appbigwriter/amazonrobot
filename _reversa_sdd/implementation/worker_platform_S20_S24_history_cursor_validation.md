# Worker Platform — S20/S24 history cursor validation

Added contract coverage for malformed opaque cursors in Ads exposure history
and notification delivery history. Both endpoints return `400` with
`cursor_invalid`; they do not fall through to an internal error or broaden the
query.

Verification:

```text
python -m pytest -q tests/test_exposure_api.py tests/test_notification_delivery_api.py
```

Result: `2 passed` (306 framework deprecation warnings).
