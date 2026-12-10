-- Explicit case scope and evidence links for SPEC-06 / US-06-01.
-- Kept in the private custom schema and covered by the existing case RLS policy.

ALTER TABLE custom_amazonrobot.cases
    ADD COLUMN IF NOT EXISTS scope jsonb NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb;

CREATE INDEX IF NOT EXISTS cases_scope_products_idx
    ON custom_amazonrobot.cases USING gin (scope);

