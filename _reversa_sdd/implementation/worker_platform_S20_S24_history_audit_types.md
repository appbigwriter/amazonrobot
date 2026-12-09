# Worker Platform — Ads/notification history audit isolation

## Entrega

History-read audit rows now use distinct object types:

- `ads_exposure_history` for Ads history reads;
- `notification_delivery_history` for notification delivery-history reads.

The data queries continue to select `ads_exposure` and `notification` rows,
so read events cannot consume a cursor slot or create an empty page in the
history they audit. Contract tests assert the distinct types.

## Verification

Passing focused command:

```text
python -m pytest -q tests/test_exposure_api.py tests/test_ads_history_api.py tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notifications.py
```

Result: `12 passed` (510 framework deprecation warnings).

An attempted combined run including `tests/test_ads_audit_api.py` was blocked
by the concurrent UI worktree removing `app/web/dist/assets`; that failure is
environmental (`StaticFiles` directory missing), not a platform assertion.
