# Worker Platform — S24 notification reconciliation PostgreSQL coverage

Added a real PostgreSQL round-trip for delivery reconciliation: a timeout
becomes `unknown`, increments attempts/version, and a stale expected version
is rejected. The test also confirms a separately unread notification does not
invalidate the original read assertion.

Verification:

```text
python -m pytest -q tests/test_notification_persistence.py tests/test_notification_delivery_api.py tests/test_notifications.py
```

Result: `10 passed` (204 framework deprecation warnings).
