# Worker Platform — S20 Ads exposure history PostgreSQL round-trip

Added an authorized integration contract for preview → audit-backed history.
It verifies policy/freshness metadata, redaction of observed spend, and
foreign-account denial using the `custom_amazonrobot` schema.

Verification:

```text
python -m pytest -q tests/test_exposure_history_api.py
```

Result: `1 passed` in 2.44s (204 framework deprecation warnings). Test cleanup
removes only the generated context's audit events.
