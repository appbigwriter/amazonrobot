-- Runtime queue, dynamic access/autonomy governance, and ops restore/incident tracking.
-- Context-scoped and RLS-protected in custom_amazonrobot only (GAP-05, GAP-06, GAP-12).

CREATE TABLE IF NOT EXISTS custom_amazonrobot.agent_jobs (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    case_id uuid,
    task_id uuid,
    specialty text NOT NULL,
    agent_version text NOT NULL DEFAULT 'v1',
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','running','paused','completed','waiting_data','blocked','failed','cancelled')),
    steps integer NOT NULL DEFAULT 0 CHECK (steps >= 0),
    cost numeric(20,6),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    cost_status text NOT NULL DEFAULT 'unknown' CHECK (cost_status IN ('known','estimated','unknown')),
    usage_event_id uuid,
    result jsonb NOT NULL DEFAULT '{}'::jsonb,
    error jsonb,
    idempotency_key text,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    started_at timestamptz,
    completed_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.access_grants (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    user_id text NOT NULL,
    display_name text NOT NULL,
    role text NOT NULL CHECK (role IN ('reader','viewer','operator','reviewer','publisher','approver','admin')),
    token_hash text NOT NULL,
    active boolean NOT NULL DEFAULT true,
    permissions_version integer NOT NULL DEFAULT 1 CHECK (permissions_version > 0),
    created_by text NOT NULL,
    revoked_by text,
    revoked_at timestamptz,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, user_id)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.autonomy_rules (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    rule_ref text NOT NULL,
    action_class text NOT NULL,
    min_amount numeric(20,6) NOT NULL DEFAULT 0 CHECK (min_amount >= 0),
    max_amount numeric(20,6) NOT NULL DEFAULT 0 CHECK (max_amount >= min_amount),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked')),
    revision integer NOT NULL DEFAULT 1 CHECK (revision > 0),
    created_by text NOT NULL,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, rule_ref)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.ops_incidents (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    incident_id text NOT NULL,
    severity text NOT NULL CHECK (severity IN ('critical','high','normal','low')),
    source text NOT NULL,
    route text NOT NULL,
    status text NOT NULL CHECK (status IN ('pending','triaged','resolved')),
    summary text NOT NULL,
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    missing_data jsonb NOT NULL DEFAULT '[]'::jsonb,
    escalation_required boolean NOT NULL DEFAULT false,
    observed_at timestamptz NOT NULL,
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, incident_id)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.ops_restore_gates (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    backup_ref text NOT NULL,
    backup_status text NOT NULL,
    restore_status text NOT NULL,
    external_state_known boolean NOT NULL,
    audit_preserved boolean NOT NULL,
    gate_status text NOT NULL CHECK (gate_status IN ('blocked','eligible_for_release_review')),
    blockers jsonb NOT NULL DEFAULT '[]'::jsonb,
    evaluated_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS agent_jobs_scope_idx
    ON custom_amazonrobot.agent_jobs(operation_id, account_id, marketplace_id, created_at DESC);
CREATE INDEX IF NOT EXISTS access_grants_token_idx
    ON custom_amazonrobot.access_grants(operation_id, account_id, marketplace_id, token_hash)
    WHERE active;

DO $$
DECLARE tbl text;
BEGIN
    FOREACH tbl IN ARRAY ARRAY['agent_jobs', 'access_grants', 'autonomy_rules', 'ops_incidents', 'ops_restore_gates']
    LOOP
        EXECUTE format('ALTER TABLE custom_amazonrobot.%I ENABLE ROW LEVEL SECURITY', tbl);
        EXECUTE format('ALTER TABLE custom_amazonrobot.%I FORCE ROW LEVEL SECURITY', tbl);
        EXECUTE format('DROP POLICY IF EXISTS operation_scope ON custom_amazonrobot.%I', tbl);
        EXECUTE format(
            'CREATE POLICY operation_scope ON custom_amazonrobot.%I USING (operation_id = custom_amazonrobot.scope_value(''app.operation_id'') AND account_id = custom_amazonrobot.scope_value(''app.account_id'') AND marketplace_id = custom_amazonrobot.scope_value(''app.marketplace_id'')) WITH CHECK (operation_id = custom_amazonrobot.scope_value(''app.operation_id'') AND account_id = custom_amazonrobot.scope_value(''app.account_id'') AND marketplace_id = custom_amazonrobot.scope_value(''app.marketplace_id''))',
            tbl
        );
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
            EXECUTE format('REVOKE ALL ON custom_amazonrobot.%I FROM anon', tbl);
        END IF;
        EXECUTE format('REVOKE ALL ON custom_amazonrobot.%I FROM PUBLIC', tbl);
    END LOOP;
END $$;
