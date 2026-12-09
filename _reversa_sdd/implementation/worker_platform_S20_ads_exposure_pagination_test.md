# Worker Platform — S20 Ads exposure history pagination coverage

Extended the Ads exposure HTTP contract with two read-only preview observations
and a cursor round-trip. The first page returns a cursor and the second page
returns the later calculation timestamp and terminates, while audit rows remain
filtered to exposure previews.

Verification:

```text
python -m pytest -q tests/test_exposure_api.py tests/test_ads_audit_api.py tests/test_ads_history_api.py
```

Result: `3 passed` (408 framework deprecation warnings).
