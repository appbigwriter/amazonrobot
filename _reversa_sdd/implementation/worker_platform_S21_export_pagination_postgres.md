# Worker Platform — S21 export pagination PostgreSQL coverage

Extended the persistence round-trip with two authorized exports. The test
asserts total count, non-null cursor on page one, page-two completion and that
the two pages contain exactly the two scoped export IDs.

Verification:

```text
python -m pytest -q tests/test_persistence.py
```

Result: `3 passed` in 14.86s against `custom_amazonrobot`; existing fixture
cleanup removes both generated exports and related context data.
