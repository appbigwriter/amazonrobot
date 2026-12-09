# Worker Platform — S19 Custom readiness history

## Entrega

- Added `WorkerPlatform.custom_readiness_history(context, product_id)` as a
  context-scoped, redacted view over active `operator:custom-readiness`
  evidence.
- Added `GET /api/products/{product_id}/custom/readiness/history` with read
  authorization and `custom:readiness-history` audit entry.
- The response contains decision status/reason, missing data and evidence/rule
  references only; it does not expose original request payloads or perform
  enrollment/deployment.

## Verification

Command:

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_readiness.py tests/test_custom_flow.py tests/test_custom_proposals.py
```

Result: `27 passed` (198 framework deprecation warnings).

Additional coverage asserts the response is context-bound, includes the
readiness evidence reference, emits the audit action, and preserves the
`external_mutation=not_executed` guarantee.

## Remaining

- PostgreSQL persistence round-trip remains covered by the existing integration
  suite; this slice does not perform schema or Supabase changes.
- Amazon enrollment/deployment remains intentionally deferred and fail-closed.
