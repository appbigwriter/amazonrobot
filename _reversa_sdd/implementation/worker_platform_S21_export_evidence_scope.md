# Worker Platform — S21 export evidence scope

## Entrega

- Report exports now validate `report.evidence_refs` before creating an export.
- References must be a non-empty-string list/tuple when supplied and every
  reference must belong to the current operation/account/marketplace context.
- Invalid references fail with `evidence_scope_denied`; malformed references
  fail with `report_export_invalid`.
- The export remains redacted, expiring and read-authorized; this check does
  not perform external I/O.

## Verification

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py tests/test_report_export_api.py
```

Result: `12 passed` (303 framework deprecation warnings). Added a focused test
that proves a foreign evidence reference is rejected before `create_export`.

## Remaining

- Export expiry/download authorization and audit remain covered by the existing
  PostgreSQL integration contract.
- As before, no unrestricted or cross-context export is permitted.
