# Worker Platform — S24 notification delivery API PostgreSQL round-trip

Extended the authenticated PostgreSQL API contract with the complete assisted
delivery flow: delivery preview, scoped delivery history, timeout
reconciliation to `unknown`, and notification read using the incremented
version. No provider dispatch occurs.

Verification:

```text
python -m pytest -q tests/test_notification_api.py
```

Result: `1 passed` (204 framework deprecation warnings) against the authorized
`custom_amazonrobot` schema.
