# Worker Platform — S21 export listing PostgreSQL coverage

The export metadata listing now has a real PostgreSQL round-trip assertion:
the created export is returned for its `kind` in the originating context and
the same query in a different context returns no rows.

Verification:

```text
python -m pytest -q tests/test_persistence.py
```

Result: `3 passed` in 17.58s. The test uses the authorized
`custom_amazonrobot` schema and cleans its generated context afterward.
