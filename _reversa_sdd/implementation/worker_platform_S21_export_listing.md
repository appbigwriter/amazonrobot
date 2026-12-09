# Worker Platform — S21 authorized export listing

## Entrega

- Added `GET /api/exports` with optional `kind=reports|executions` and bounded
  `limit`.
- Persistence lists only current operation/account/marketplace rows and
  returns metadata (including expiry) without export payloads.
- Reads are audited as `export:list`; download and metadata routes retain their
  own authorization/audit checks.
- No schema change or external side effect was introduced.

## Verification

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py tests/test_report_export_api.py
```

Result: `12 passed` (306 framework deprecation warnings). The API contract
asserts kind filtering, expiry metadata and the list audit event; existing
PostgreSQL export tests continue to pass.

## Remaining

- Export payload downloads remain separately expiring and context-authorized;
  list results are metadata-only by design.
