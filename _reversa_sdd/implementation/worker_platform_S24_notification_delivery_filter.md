# Worker Platform — S24 notification delivery filter

## Entrega

- Added contextual `delivery_status` filtering to notification listing.
- Supported states are `pending`, `delivered`, `failed`, `suppressed`,
  `expired`, and `unknown`; invalid values fail closed at the HTTP contract
  and persistence layer.
- The filter is applied together with operation/account/marketplace and
  recipient predicates, preserving existing pagination and audit metadata.
- This makes failed/unknown delivery visible for reconciliation without
  sending, retrying, or exposing another context's notification.

## Verification

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_contracts.py tests/test_notifications.py
python -m pytest -q tests/test_notification_persistence.py
```

Results: `13 passed` contract/unit tests and `1 passed` PostgreSQL persistence
test. The API test covers pending and unknown filters and retains the existing
timeout reconciliation/read/preference checks.

## Remaining

- Delivery remains assisted: provider dispatch is not performed by this
  endpoint; `unknown` remains visible until an authorized reconciliation.
