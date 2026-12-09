# Worker Platform — S20 Ads history bounded limit

## Correção

Bounded `limit` validation is now enforced at the Ads exposure-history HTTP
boundary (`1..100`), matching persistence and the Custom/export history
contracts. Invalid limits are rejected before a database query.

## Verification

```text
python -m pytest -q tests/test_exposure_api.py
```

Result: `1 passed` (204 framework deprecation warnings), including invalid
cursor and `limit=101` rejection.
