# Worker Platform — S20 Ads limited-test history pagination

## Entrega

- Added bounded integer `cursor` and `limit` pagination to
  `GET /api/ads/limited-tests/{test_id}/history`.
- Timeline items remain redacted to phase/status/version fields; budget and raw
  monitoring metrics are not returned.
- Context authorization and `external_mutation=not_executed` remain unchanged.

## Verification

```text
python -m pytest -q tests/test_ads_history_api.py
```

Result: `1 passed` (204 framework deprecation warnings), covering two pages,
cursor termination and invalid limit rejection.
