# Worker Platform — S21 export listing pagination

## Entrega

- Added integer cursor pagination and `total` to `GET /api/exports` and the
  persistence listing method.
- Cursor/limit validation is explicit; every query remains scoped to
  operation/account/marketplace and optional export kind.
- Results remain metadata-only and include expiry state; payload downloads are
  unchanged.

## Verification

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py tests/test_report_export_api.py tests/test_persistence.py
```

Result: `15 passed` (306 framework deprecation warnings).
