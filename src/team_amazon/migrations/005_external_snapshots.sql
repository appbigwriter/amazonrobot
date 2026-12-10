-- Persisted, context-scoped snapshots returned by external providers.

CREATE TABLE IF NOT EXISTS custom_amazonrobot.external_snapshots (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    provider text NOT NULL,
    snapshot_ref text NOT NULL,
    checksum text NOT NULL,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    row_count integer NOT NULL DEFAULT 0 CHECK (row_count >= 0),
    status text NOT NULL CHECK (status IN ('observed','partial','waiting_data','failed')),
    evidence_id uuid,
    observed_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, provider, snapshot_ref)
);

CREATE INDEX IF NOT EXISTS external_snapshots_scope_idx
    ON custom_amazonrobot.external_snapshots(operation_id, account_id, marketplace_id, provider, observed_at DESC);

ALTER TABLE custom_amazonrobot.external_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_amazonrobot.external_snapshots FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS operation_scope ON custom_amazonrobot.external_snapshots;
CREATE POLICY operation_scope ON custom_amazonrobot.external_snapshots
    USING (operation_id = custom_amazonrobot.scope_value('app.operation_id')
       AND account_id = custom_amazonrobot.scope_value('app.account_id')
       AND marketplace_id = custom_amazonrobot.scope_value('app.marketplace_id'))
    WITH CHECK (operation_id = custom_amazonrobot.scope_value('app.operation_id')
       AND account_id = custom_amazonrobot.scope_value('app.account_id')
       AND marketplace_id = custom_amazonrobot.scope_value('app.marketplace_id'));

REVOKE ALL ON custom_amazonrobot.external_snapshots FROM PUBLIC;
REVOKE ALL ON custom_amazonrobot.external_snapshots FROM anon;
