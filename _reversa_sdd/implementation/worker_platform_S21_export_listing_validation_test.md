# Worker Platform — S21 export listing validation coverage

Added HTTP contract coverage for a negative export-list cursor. FastAPI rejects
`cursor=-1` with `422` before persistence access, while foreign-context access
continues to return `403`.

Verification:

```text
python -m pytest -q tests/test_report_export_metadata.py
```

Result: `3 passed` (204 framework deprecation warnings).
