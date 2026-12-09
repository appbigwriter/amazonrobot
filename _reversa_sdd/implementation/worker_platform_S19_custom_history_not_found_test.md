# Worker Platform — S19 Custom history not-found coverage

Added a fail-closed HTTP assertion for a product that does not belong to the
context: Custom readiness history returns `404`, without disclosing whether
readiness evidence exists elsewhere.

Verification:

```text
python -m pytest -q tests/test_custom_api.py
```

Result: `1 passed` (204 framework deprecation warnings).
