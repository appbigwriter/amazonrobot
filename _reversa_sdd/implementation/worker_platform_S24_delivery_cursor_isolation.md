# Worker Platform — S24 delivery cursor isolation

## Entrega

- Delivery preview/reconciliation audit events now use `object_type=
  notification_delivery`.
- Delivery-history reads query that type, excluding notification creation/read
  events before pagination. Read audits remain `notification_delivery_history`.
- This prevents unrelated notification events from consuming cursor pages or
  yielding empty delivery-history pages.

## Verification

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notifications.py
```

Result: `10 passed` (306 framework deprecation warnings).
