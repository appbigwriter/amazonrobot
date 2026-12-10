-- Team Amazon onboarding sessions (SPEC-11 / US-11-01..04).
-- Context-scoped and RLS-protected in custom_amazonrobot only.

CREATE TABLE IF NOT EXISTS custom_amazonrobot.onboarding_sessions (
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    session_id text NOT NULL DEFAULT 'default',
    state jsonb NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    status text NOT NULL CHECK (status IN ('draft', 'waiting_data', 'ready_to_start')),
    updated_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (operation_id, account_id, marketplace_id, session_id)
);

CREATE INDEX IF NOT EXISTS onboarding_sessions_scope_idx
    ON custom_amazonrobot.onboarding_sessions(operation_id, account_id, marketplace_id, updated_at DESC);

ALTER TABLE custom_amazonrobot.onboarding_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_amazonrobot.onboarding_sessions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS operation_scope ON custom_amazonrobot.onboarding_sessions;
CREATE POLICY operation_scope ON custom_amazonrobot.onboarding_sessions
USING (
    operation_id = custom_amazonrobot.scope_value('app.operation_id')
    AND account_id = custom_amazonrobot.scope_value('app.account_id')
    AND marketplace_id = custom_amazonrobot.scope_value('app.marketplace_id')
)
WITH CHECK (
    operation_id = custom_amazonrobot.scope_value('app.operation_id')
    AND account_id = custom_amazonrobot.scope_value('app.account_id')
    AND marketplace_id = custom_amazonrobot.scope_value('app.marketplace_id')
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        EXECUTE 'REVOKE ALL ON custom_amazonrobot.onboarding_sessions FROM anon';
    END IF;
END $$;

REVOKE ALL ON custom_amazonrobot.onboarding_sessions FROM PUBLIC;
