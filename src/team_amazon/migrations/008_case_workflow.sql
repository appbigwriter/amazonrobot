-- Persist bounded prioritization and recurrence state for case operations.
ALTER TABLE custom_amazonrobot.cases
    ADD COLUMN IF NOT EXISTS workflow jsonb NOT NULL DEFAULT '{}'::jsonb;
