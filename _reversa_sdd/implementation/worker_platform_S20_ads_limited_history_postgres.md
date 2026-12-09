# Worker Platform — S20 Ads limited-test history PostgreSQL round-trip

Added an authorized integration contract that seeds the three limited-test
phase evidence types, reads two bounded history pages, confirms raw metrics are
redacted, and denies a foreign account context.

Verification:

```text
python -m pytest -q tests/test_ads_limited_history_api.py
```

Result: `1 passed` in 3.59s (204 framework deprecation warnings) against
`custom_amazonrobot`; generated evidence/audit rows are cleaned by scope.
