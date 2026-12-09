# Worker Platform — S20 Ads exposure history

## Entrega

- Added `WorkerPlatform.ads_exposure_history(context, limit, cursor)` backed by
  the context-scoped, paginated audit query (`object_type=ads_exposure`).
- Added `GET /api/ads/exposure/history` with read authorization and
  `ads:exposure-history` audit entry.
- The response is intentionally redacted: event time/result, policy revision
  and increase-blocked state are retained; spend inputs and credentials are
  never returned. No Amazon or Ads mutation occurs.

## Verification

```text
python -m pytest -q tests/test_exposure_api.py tests/test_ads_audit_api.py tests/test_ads_history_api.py
```

Result: `3 passed` (400 framework deprecation warnings).

The contract test covers preview-to-history roundtrip, policy metadata,
containment state, and the history audit event. PostgreSQL uses the existing
scoped `list_audit_page` implementation with an opaque cursor.

## Remaining

- Continuous Ads readings remain operator/provider inputs until an authorized
  external capability is enabled; this endpoint does not imply a native Amazon
  budget guarantee.
