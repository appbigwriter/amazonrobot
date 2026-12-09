# Worker Platform — S17 Custom approval stale revision coverage

Extended the PostgreSQL Custom proposal flow with a stale reviewer approval
attempt. Approval expecting revision 1 is rejected after revision 2 exists;
only the current revision can be approved.

Verification:

```text
python -m pytest -q tests/test_custom_proposal_api.py
```

Result: `1 passed` in 9.20s (204 framework deprecation warnings).
