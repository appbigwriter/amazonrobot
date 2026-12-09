# Worker Platform — S21 export persistence limits

Added direct PostgreSQL assertions for export listing bounds: `limit=101` and
negative cursor fail with domain validation before result processing.

Verification:

```text
python -m pytest -q tests/test_persistence.py
```

Result: `3 passed` in 21.06s.
