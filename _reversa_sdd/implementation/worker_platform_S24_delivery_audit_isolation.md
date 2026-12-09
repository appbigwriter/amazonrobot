# Worker Platform — S24 delivery audit isolation

Added a PostgreSQL assertion for the `object_id` predicate used by delivery
history. The audit page now proves that events for another object in the same
context are excluded while the existing cursor/filter checks remain intact.

Verification:

```text
python -m pytest -q tests/test_persistence.py
```

Result: `3 passed` in 17.72s against the authorized `custom_amazonrobot`
schema. Generated test context data is cleaned by the existing fixture.
