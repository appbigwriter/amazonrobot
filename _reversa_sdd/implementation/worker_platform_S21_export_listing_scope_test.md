# Worker Platform — S21 export listing scope coverage

Added an HTTP assertion that `GET /api/exports` denies a foreign account even
when the caller knows the operation and export kind. This complements the real
PostgreSQL context-isolation round-trip.

Verification:

```text
python -m pytest -q tests/test_report_export_metadata.py
```

Result: `3 passed` (204 framework deprecation warnings).
