# Worker Platform — S19 Custom readiness history PostgreSQL round-trip

Added an authorized integration contract for Custom readiness history. The
test creates a scoped product/evidence fixture, records a readiness assessment,
reads the bounded redacted history, and verifies foreign-account denial.

Verification:

```text
python -m pytest -q tests/test_custom_history_api.py
```

Result: `1 passed` in 3.96s (204 framework deprecation warnings) against
`custom_amazonrobot`. Cleanup removes only the generated context's products,
evidence and audit rows.
