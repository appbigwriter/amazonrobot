# Worker Platform — S24 notification contract parity

## Entrega

- Extended the pure notification listing contract with the same
  `delivery_status` filter exposed by the HTTP/PostgreSQL path.
- Valid statuses are checked before filtering, so invalid provider states fail
  closed consistently with persistence (`delivery_status_invalid`).
- Existing context and recipient filtering remains unchanged.

## Verification

```text
python -m pytest -q tests/test_notifications.py tests/test_notification_delivery_api.py tests/test_notification_persistence.py
```

Result: `10 passed` (202 framework deprecation warnings).

Coverage includes pending/unknown selection and invalid-state rejection in the
pure contract, API delivery visibility, and PostgreSQL persistence behavior.
