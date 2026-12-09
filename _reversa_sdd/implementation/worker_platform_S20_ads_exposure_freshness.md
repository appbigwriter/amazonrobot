# Worker Platform — S20 Ads exposure freshness

## Entrega

- Enriched the Ads exposure audit/history record with safe operational freshness
  metadata: observed-spend status, spend age and calculation timestamp.
- `GET /api/ads/exposure/history` now returns these fields alongside policy
  revision and the increase-blocked decision, allowing operators to see stale
  readings without exporting spend inputs or credentials.
- The preview remains read-only and no native Amazon Ads guarantee is inferred.

## Verification

```text
python -m pytest -q tests/test_exposure_api.py tests/test_ads_audit_api.py tests/test_ads_history_api.py tests/test_ads_monitoring_api.py
```

Result: `6 passed` (606 framework deprecation warnings). The contract asserts
policy, containment, observed status, age and calculation timestamp in the
history response.

## Remaining

- Continuous readings remain operator/provider inputs until an authorized Ads
  capability is enabled; stale data continues to block increases.
