# Worker Platform — history audit page limit PostgreSQL coverage

Added a persistence assertion that `list_audit_page(limit=101)` fails with a
domain validation error. This protects the bounded pagination contract used by
Ads exposure and notification delivery histories.

Verification:

```text
python -m pytest -q tests/test_persistence.py
```

Result: `3 passed` in 23.52s.
