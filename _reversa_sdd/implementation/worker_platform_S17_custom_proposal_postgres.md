# Worker Platform — S17 Custom proposal PostgreSQL round-trip

Added an authorized integration contract for Custom proposal prepare, revision,
reviewer approval and contextual history. It verifies revision progression,
foreign-account denial and `external_mutation=not_executed`; evidence refs are
seeded in the same operation/account/marketplace.

Verification:

```text
python -m pytest -q tests/test_custom_proposal_api.py
```

Result: `1 passed` in 5.01s (204 framework deprecation warnings) against
`custom_amazonrobot`; generated products/evidence/audit rows are cleaned.
