# Worker Platform — S24 notification delivery history

## Entrega

- Added `GET /api/notifications/{notification_id}/delivery-history`.
- Added `WorkerPlatform.notification_delivery_history`, backed by the
  context-scoped and `object_id`-scoped audit page query.
- The response exposes only delivery preview/reconciliation outcome, channel,
  provider status, version and timestamps. Notification content and recipient
  payloads are not copied into the history response.
- Added `object_id` as an explicit audit-page predicate and cursor filter so
  pagination cannot mix notification histories.

## Verification

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_persistence.py tests/test_persistence.py
```

Result: `6 passed` (303 framework deprecation warnings). The contract test
covers preview history, scoped event selection, and delivery-history auditing;
the PostgreSQL persistence tests cover the updated audit-page query path.

## Remaining

- Provider dispatch remains disabled. `unknown` outcomes are recorded for
  reconciliation and never retried blindly.
