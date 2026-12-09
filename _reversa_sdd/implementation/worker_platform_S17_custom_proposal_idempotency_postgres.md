# Worker Platform — S17 Custom proposal idempotency coverage

Extended the PostgreSQL Custom proposal API round-trip with a replay of the
same prepare request and idempotency key. The replay returns the original
evidence ID before revision/approval, proving no duplicate dossier is created.

Verification:

```text
python -m pytest -q tests/test_custom_proposal_api.py
```

Result: `1 passed` in 9.15s (204 framework deprecation warnings).
