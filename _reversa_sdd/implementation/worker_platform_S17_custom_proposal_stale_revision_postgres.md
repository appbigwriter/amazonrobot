# Worker Platform — S17 Custom proposal stale revision coverage

Extended the PostgreSQL Custom proposal round-trip with an optimistic
concurrency check: after revision 2 exists, a revision request expecting 1 is
rejected (`400`) and approval proceeds only from the current revision.

Verification:

```text
python -m pytest -q tests/test_custom_proposal_api.py
```

Result: `1 passed` in 7.01s (204 framework deprecation warnings).
