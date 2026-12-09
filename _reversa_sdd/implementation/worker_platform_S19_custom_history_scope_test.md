# Worker Platform — S19 Custom history scope regression

Added an HTTP contract assertion that a readiness-history lookup with a foreign
account context is denied (`403`), alongside cursor and invalid-limit checks.
This verifies server-side context authorization for read-by-product history.

Verification:

```text
python -m pytest -q tests/test_custom_api.py
```

Result: `1 passed` (204 framework deprecation warnings).
