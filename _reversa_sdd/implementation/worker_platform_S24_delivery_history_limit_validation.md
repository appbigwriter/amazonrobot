# Worker Platform — S24 delivery history bounded limit

Added HTTP contract coverage that notification delivery history rejects
`limit=101` with `422`, matching the existing cursor and context-denial checks
and the bounded Ads/Custom/export history contracts.

Verification:

```text
python -m pytest -q tests/test_notification_delivery_api.py
```

Result: `1 passed` (204 framework deprecation warnings).
