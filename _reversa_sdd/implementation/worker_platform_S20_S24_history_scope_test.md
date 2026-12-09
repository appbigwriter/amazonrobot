# Worker Platform — S20/S24 history scope coverage

Added foreign-account denial assertions for both:

- `GET /api/ads/exposure/history`;
- `GET /api/notifications/{notification_id}/delivery-history`.

Known object IDs cannot bypass context authorization.

Verification:

```text
python -m pytest -q tests/test_exposure_api.py tests/test_notification_delivery_api.py
```

Result: `2 passed` (306 framework deprecation warnings).
