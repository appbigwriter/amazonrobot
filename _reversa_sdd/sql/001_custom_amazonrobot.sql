-- Team Amazon persistence baseline.
-- This migration is intentionally scoped to custom_amazonrobot only.
-- No anonymous/public grants are created; every table is RLS protected.

CREATE SCHEMA IF NOT EXISTS custom_amazonrobot;
REVOKE ALL ON SCHEMA custom_amazonrobot FROM PUBLIC;

CREATE TABLE IF NOT EXISTS custom_amazonrobot.schema_migrations (
    version text PRIMARY KEY,
    checksum text,
    applied_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE custom_amazonrobot.schema_migrations ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_amazonrobot.schema_migrations ADD COLUMN IF NOT EXISTS checksum text;

CREATE TABLE IF NOT EXISTS custom_amazonrobot.products (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    name text NOT NULL,
    archived boolean NOT NULL DEFAULT false,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.cases (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    report text NOT NULL,
    hypothesis text NOT NULL,
    status text NOT NULL DEFAULT 'detected',
    verified boolean NOT NULL DEFAULT false,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.tasks (
    id uuid PRIMARY KEY,
    case_id uuid NOT NULL REFERENCES custom_amazonrobot.cases(id),
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    title text NOT NULL,
    assignee text NOT NULL,
    criterion text NOT NULL,
    status text NOT NULL DEFAULT 'todo',
    priority integer NOT NULL DEFAULT 0,
    depends_on uuid[] NOT NULL DEFAULT '{}',
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.evidences (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    source_type text NOT NULL,
    source_ref text NOT NULL,
    checksum text NOT NULL,
    classification text NOT NULL,
    access_scope text NOT NULL DEFAULT 'operation',
    status text NOT NULL DEFAULT 'active',
    observed_at timestamptz NOT NULL,
    collected_at timestamptz NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, checksum),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.proposals (
    id uuid PRIMARY KEY,
    case_id uuid NOT NULL REFERENCES custom_amazonrobot.cases(id),
    supersedes_id uuid REFERENCES custom_amazonrobot.proposals(id),
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    offer_ref text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    payload jsonb NOT NULL,
    status text NOT NULL DEFAULT 'draft',
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (case_id, revision),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.proposal_evidence_refs (
    proposal_id uuid NOT NULL REFERENCES custom_amazonrobot.proposals(id) ON DELETE CASCADE,
    evidence_id uuid NOT NULL REFERENCES custom_amazonrobot.evidences(id),
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    attached_by text NOT NULL,
    attached_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (proposal_id, evidence_id, revision)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.approval_decisions (
    id uuid PRIMARY KEY,
    proposal_id uuid NOT NULL REFERENCES custom_amazonrobot.proposals(id) ON DELETE CASCADE,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    payload jsonb NOT NULL,
    payload_hash text NOT NULL,
    pause_generation bigint NOT NULL DEFAULT 0 CHECK (pause_generation >= 0),
    decision text NOT NULL CHECK (decision IN ('approved','rejected','changes_requested','revoked')),
    actor_id text NOT NULL,
    reason text,
    command_key text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, command_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.executions (
    id uuid PRIMARY KEY,
    proposal_id uuid NOT NULL REFERENCES custom_amazonrobot.proposals(id),
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    payload jsonb NOT NULL,
    payload_hash text NOT NULL,
    status text NOT NULL CHECK (status IN ('prepared','sent_assisted','confirmed','partial','unknown','failed','paused')),
    mode text NOT NULL DEFAULT 'assisted' CHECK (mode IN ('assisted','simulated')),
    idempotency_key text,
    sent_at timestamptz,
    confirmed_at timestamptz,
    external_reference text,
    verification jsonb NOT NULL DEFAULT '{}'::jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.publication_attempts (
    id uuid PRIMARY KEY,
    proposal_id uuid NOT NULL REFERENCES custom_amazonrobot.proposals(id),
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    payload jsonb NOT NULL,
    payload_hash text NOT NULL,
    status text NOT NULL CHECK (status IN ('prepared','sent_assisted','confirmed','partial','unknown','failed')),
    idempotency_key text,
    send_idempotency_key text,
    external_reference text,
    verification jsonb NOT NULL DEFAULT '{}'::jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, idempotency_key),
    UNIQUE (operation_id, send_idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.pause_barriers (
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    status text NOT NULL CHECK (status IN ('running','requested','paused')),
    generation bigint NOT NULL DEFAULT 0 CHECK (generation >= 0),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    requested_by text,
    reason text,
    requested_at timestamptz,
    paused_at timestamptz,
    resumed_at timestamptz,
    PRIMARY KEY (operation_id, account_id, marketplace_id)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.export_jobs (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('executions','audit','reports')),
    payload jsonb NOT NULL,
    checksum text NOT NULL,
    idempotency_key text,
    created_by text NOT NULL,
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.audit_events (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    actor_id text NOT NULL,
    actor_type text NOT NULL,
    action text NOT NULL,
    object_type text NOT NULL,
    object_id text NOT NULL,
    result text NOT NULL,
    correlation_id text,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    occurred_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.idempotency_keys (
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    key text NOT NULL,
    resource_type text NOT NULL,
    resource_id uuid NOT NULL,
    response jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (operation_id, key)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.sync_checkpoints (
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    provider text NOT NULL,
    next_token text,
    status text NOT NULL CHECK (status IN ('partial','completed','failed')),
    items_seen bigint NOT NULL DEFAULT 0 CHECK (items_seen >= 0),
    last_error_code text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (operation_id, account_id, marketplace_id, provider)
);

-- Internal notifications are scoped to both the operational context and the
-- recipient.  External channels are represented as requested/effective
-- preferences only; this schema never dispatches messages.
CREATE TABLE IF NOT EXISTS custom_amazonrobot.notification_preferences (
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    recipient_id text NOT NULL,
    channels jsonb NOT NULL DEFAULT '{"internal":true,"email":false,"sms":false,"webhook":false}'::jsonb,
    requested_channels jsonb NOT NULL DEFAULT '{"internal":true,"email":false,"sms":false,"webhook":false}'::jsonb,
    frequency text NOT NULL DEFAULT 'immediate' CHECK (frequency IN ('immediate','digest','off')),
    quiet_hours jsonb NOT NULL DEFAULT '{}'::jsonb,
    pending_reasons jsonb NOT NULL DEFAULT '[]'::jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_by text NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (operation_id, account_id, marketplace_id, recipient_id)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.notifications (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    recipient_id text NOT NULL,
    event_id text NOT NULL,
    event_type text NOT NULL,
    severity text NOT NULL CHECK (severity IN ('info','notice','warning','critical')),
    title text NOT NULL,
    object_ref text NOT NULL,
    occurred_at timestamptz NOT NULL,
    read boolean NOT NULL DEFAULT false,
    read_at timestamptz,
    delivery_status text NOT NULL DEFAULT 'pending' CHECK (delivery_status IN ('pending','delivered','failed','suppressed','expired','unknown')),
    delivery_attempts integer NOT NULL DEFAULT 0 CHECK (delivery_attempts >= 0),
    group_key text NOT NULL,
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, recipient_id, event_id),
    UNIQUE (operation_id, idempotency_key)
);

-- Budget envelopes and reservations are internal accounting only. They do not
-- authorize or dispatch an external Ads action; unknown spend keeps a
-- reservation retained until an explicit reconciliation.
CREATE TABLE IF NOT EXISTS custom_amazonrobot.budget_envelopes (
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    envelope_ref text NOT NULL,
    period_start date NOT NULL,
    period_end date NOT NULL,
    currency text NOT NULL,
    limit_amount numeric(20,6) NOT NULL CHECK (limit_amount >= 0),
    observed_spend numeric(20,6),
    pending_estimate numeric(20,6) NOT NULL DEFAULT 0 CHECK (pending_estimate >= 0),
    safety_margin numeric(20,6) NOT NULL DEFAULT 0 CHECK (safety_margin >= 0),
    policy_revision text NOT NULL,
    economic_model jsonb NOT NULL DEFAULT '{}'::jsonb,
    economic_status text NOT NULL DEFAULT 'missing' CHECK (economic_status IN ('missing','published','estimated','stale')),
    economic_valid_until date,
    observed_spend_at timestamptz,
    observed_spend_status text NOT NULL DEFAULT 'unknown' CHECK (observed_spend_status IN ('known','estimated','unknown')),
    spend_tolerance_seconds integer NOT NULL DEFAULT 3600 CHECK (spend_tolerance_seconds >= 0),
    native_limit_verified boolean NOT NULL DEFAULT false,
    containment_action text NOT NULL DEFAULT 'review_policy',
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_by text NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency),
    CHECK (period_end >= period_start)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.budget_reservations (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    envelope_ref text NOT NULL,
    period_start date NOT NULL,
    period_end date NOT NULL,
    currency text NOT NULL,
    reservation_ref text NOT NULL,
    amount numeric(20,6) NOT NULL CHECK (amount > 0),
    status text NOT NULL CHECK (status IN ('reserved','consumed','unknown','released')),
    idempotency_key text,
    external_reference text,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, currency, reservation_ref),
    UNIQUE (operation_id, idempotency_key)
);

-- Knowledge rules are contextual evidence, never execution permissions.  Each
-- revision is retained so decisions can point at the exact historical rule.
CREATE TABLE IF NOT EXISTS custom_amazonrobot.knowledge_rules (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    rule_ref text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    source_ref text,
    source_kind text NOT NULL CHECK (source_kind IN ('official','business','inference')),
    consulted_at timestamptz NOT NULL,
    scope jsonb NOT NULL DEFAULT '{"marketplace_ids":[],"categories":[],"programs":[]}'::jsonb,
    status text NOT NULL CHECK (status IN ('draft','reviewed','stale','conflicting','retired')),
    summary text NOT NULL,
    support_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    affected_decisions jsonb NOT NULL DEFAULT '[]'::jsonb,
    supersedes_id uuid,
    idempotency_key text,
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    UNIQUE (operation_id, account_id, marketplace_id, rule_ref, revision),
    UNIQUE (operation_id, idempotency_key),
    FOREIGN KEY (supersedes_id) REFERENCES custom_amazonrobot.knowledge_rules(id) ON DELETE RESTRICT
);

-- Metered AI/tool consumption is deliberately separate from Ads budgets.
-- Unknown cost stays NULL so the UI cannot present unmeasured work as free.
CREATE TABLE IF NOT EXISTS custom_amazonrobot.usage_events (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    task_id text NOT NULL,
    agent_id text NOT NULL,
    units numeric(20,6) NOT NULL CHECK (units >= 0),
    currency text NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
    cost numeric(20,6),
    cost_status text NOT NULL CHECK (cost_status IN ('known','estimated','unknown')),
    period text NOT NULL,
    cost_domain text NOT NULL DEFAULT 'ai' CHECK (cost_domain = 'ai'),
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key text,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((cost_status = 'unknown' AND cost IS NULL) OR (cost_status IN ('known','estimated') AND cost IS NOT NULL)),
    UNIQUE (operation_id, idempotency_key)
);

-- Additive guards for a schema that may already contain an earlier scaffold.
ALTER TABLE custom_amazonrobot.products ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 1;
ALTER TABLE custom_amazonrobot.proposals ADD COLUMN IF NOT EXISTS supersedes_id uuid;
ALTER TABLE custom_amazonrobot.executions ADD COLUMN IF NOT EXISTS pause_generation bigint NOT NULL DEFAULT 0;
ALTER TABLE custom_amazonrobot.products ADD COLUMN IF NOT EXISTS asin text;
ALTER TABLE custom_amazonrobot.products ADD COLUMN IF NOT EXISTS sku text;
ALTER TABLE custom_amazonrobot.products ADD COLUMN IF NOT EXISTS currency text;
ALTER TABLE custom_amazonrobot.products ADD COLUMN IF NOT EXISTS attributes jsonb NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE custom_amazonrobot.products ADD COLUMN IF NOT EXISTS observed jsonb NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS economic_model jsonb NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS economic_status text NOT NULL DEFAULT 'missing';
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS economic_valid_until date;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS observed_spend_at timestamptz;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS observed_spend_status text NOT NULL DEFAULT 'unknown';
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS spend_tolerance_seconds integer NOT NULL DEFAULT 3600;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS native_limit_verified boolean NOT NULL DEFAULT false;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD COLUMN IF NOT EXISTS containment_action text NOT NULL DEFAULT 'review_policy';
ALTER TABLE custom_amazonrobot.budget_envelopes DROP CONSTRAINT IF EXISTS budget_economic_status_check;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD CONSTRAINT budget_economic_status_check CHECK (economic_status IN ('missing','published','estimated','stale'));
ALTER TABLE custom_amazonrobot.budget_envelopes DROP CONSTRAINT IF EXISTS budget_observed_spend_status_check;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD CONSTRAINT budget_observed_spend_status_check CHECK (observed_spend_status IN ('known','estimated','unknown'));
ALTER TABLE custom_amazonrobot.budget_envelopes DROP CONSTRAINT IF EXISTS budget_spend_tolerance_check;
ALTER TABLE custom_amazonrobot.budget_envelopes ADD CONSTRAINT budget_spend_tolerance_check CHECK (spend_tolerance_seconds >= 0);
ALTER TABLE custom_amazonrobot.cases ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 1;
ALTER TABLE custom_amazonrobot.tasks ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 1;
ALTER TABLE custom_amazonrobot.evidences ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 1;
ALTER TABLE custom_amazonrobot.idempotency_keys ADD COLUMN IF NOT EXISTS account_id text;
ALTER TABLE custom_amazonrobot.idempotency_keys ADD COLUMN IF NOT EXISTS marketplace_id text;

CREATE INDEX IF NOT EXISTS products_scope_idx ON custom_amazonrobot.products(operation_id, account_id, marketplace_id);
CREATE UNIQUE INDEX IF NOT EXISTS products_scope_sku_idx ON custom_amazonrobot.products(operation_id, account_id, marketplace_id, sku) WHERE sku IS NOT NULL;
CREATE INDEX IF NOT EXISTS cases_scope_idx ON custom_amazonrobot.cases(operation_id, account_id, marketplace_id);
CREATE INDEX IF NOT EXISTS tasks_scope_idx ON custom_amazonrobot.tasks(operation_id, account_id, marketplace_id);
CREATE INDEX IF NOT EXISTS evidences_scope_idx ON custom_amazonrobot.evidences(operation_id, account_id, marketplace_id);
CREATE INDEX IF NOT EXISTS proposals_scope_idx ON custom_amazonrobot.proposals(operation_id, account_id, marketplace_id);
CREATE INDEX IF NOT EXISTS proposals_supersedes_idx ON custom_amazonrobot.proposals(operation_id, account_id, marketplace_id, supersedes_id);
CREATE INDEX IF NOT EXISTS proposal_evidence_scope_idx ON custom_amazonrobot.proposal_evidence_refs(operation_id, account_id, marketplace_id, proposal_id, revision);
CREATE INDEX IF NOT EXISTS approval_decisions_scope_idx ON custom_amazonrobot.approval_decisions(operation_id, account_id, marketplace_id, proposal_id, revision, created_at);
CREATE INDEX IF NOT EXISTS executions_scope_idx ON custom_amazonrobot.executions(operation_id, account_id, marketplace_id, created_at);
CREATE INDEX IF NOT EXISTS publication_attempts_scope_idx ON custom_amazonrobot.publication_attempts(operation_id, account_id, marketplace_id, proposal_id, created_at);
CREATE INDEX IF NOT EXISTS pause_barriers_scope_idx ON custom_amazonrobot.pause_barriers(operation_id, account_id, marketplace_id, status);
CREATE INDEX IF NOT EXISTS export_jobs_scope_idx ON custom_amazonrobot.export_jobs(operation_id, account_id, marketplace_id, created_at);

-- Keep the relationship safe for pre-existing installs created before the
-- approval table was added. Deleting a proposal explicitly removes only its
-- dependent decision history; ordinary proposal updates never cascade.
ALTER TABLE custom_amazonrobot.approval_decisions DROP CONSTRAINT IF EXISTS approval_decisions_proposal_id_fkey;
ALTER TABLE custom_amazonrobot.approval_decisions ADD CONSTRAINT approval_decisions_proposal_id_fkey FOREIGN KEY (proposal_id) REFERENCES custom_amazonrobot.proposals(id) ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS audit_scope_idx ON custom_amazonrobot.audit_events(operation_id, account_id, marketplace_id, occurred_at);
CREATE INDEX IF NOT EXISTS sync_checkpoints_scope_idx ON custom_amazonrobot.sync_checkpoints(operation_id, account_id, marketplace_id, provider);
CREATE INDEX IF NOT EXISTS notification_preferences_scope_idx ON custom_amazonrobot.notification_preferences(operation_id, account_id, marketplace_id, recipient_id);
CREATE INDEX IF NOT EXISTS notifications_scope_idx ON custom_amazonrobot.notifications(operation_id, account_id, marketplace_id, recipient_id, read, occurred_at DESC);
CREATE INDEX IF NOT EXISTS notifications_group_idx ON custom_amazonrobot.notifications(operation_id, account_id, marketplace_id, recipient_id, group_key, occurred_at DESC);
CREATE INDEX IF NOT EXISTS budget_envelopes_scope_idx ON custom_amazonrobot.budget_envelopes(operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end);
CREATE INDEX IF NOT EXISTS budget_reservations_scope_idx ON custom_amazonrobot.budget_reservations(operation_id, account_id, marketplace_id, envelope_ref, period_start, period_end, status);
CREATE INDEX IF NOT EXISTS knowledge_rules_scope_idx ON custom_amazonrobot.knowledge_rules(operation_id, account_id, marketplace_id, rule_ref, revision);
CREATE INDEX IF NOT EXISTS knowledge_rules_status_idx ON custom_amazonrobot.knowledge_rules(operation_id, account_id, marketplace_id, status, consulted_at);
CREATE INDEX IF NOT EXISTS usage_events_scope_idx ON custom_amazonrobot.usage_events(operation_id, account_id, marketplace_id, period, created_at);

-- Context is set with SET LOCAL by persistence.py. Missing context returns no rows.
CREATE OR REPLACE FUNCTION custom_amazonrobot.scope_value(key text)
RETURNS text LANGUAGE sql STABLE AS $scope$
    SELECT current_setting(key, true)
$scope$;

DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY['products','cases','tasks','evidences','proposals','proposal_evidence_refs','approval_decisions','executions','publication_attempts','pause_barriers','export_jobs','audit_events','idempotency_keys','sync_checkpoints','notification_preferences','notifications','budget_envelopes','budget_reservations','knowledge_rules','usage_events'] LOOP
        EXECUTE format('ALTER TABLE custom_amazonrobot.%I ENABLE ROW LEVEL SECURITY', table_name);
        EXECUTE format('ALTER TABLE custom_amazonrobot.%I FORCE ROW LEVEL SECURITY', table_name);
        EXECUTE format('DROP POLICY IF EXISTS operation_scope ON custom_amazonrobot.%I', table_name);
        EXECUTE format($policy$
            CREATE POLICY operation_scope ON custom_amazonrobot.%I
            USING (
                operation_id = custom_amazonrobot.scope_value('app.operation_id')
                AND account_id = custom_amazonrobot.scope_value('app.account_id')
                AND marketplace_id = custom_amazonrobot.scope_value('app.marketplace_id')
            )
            WITH CHECK (
                operation_id = custom_amazonrobot.scope_value('app.operation_id')
                AND account_id = custom_amazonrobot.scope_value('app.account_id')
                AND marketplace_id = custom_amazonrobot.scope_value('app.marketplace_id')
            )
        $policy$, table_name);
    END LOOP;
END $$;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        EXECUTE 'REVOKE ALL ON SCHEMA custom_amazonrobot FROM anon';
        EXECUTE 'REVOKE ALL ON custom_amazonrobot.products, custom_amazonrobot.cases, custom_amazonrobot.tasks, custom_amazonrobot.evidences, custom_amazonrobot.proposals, custom_amazonrobot.proposal_evidence_refs, custom_amazonrobot.approval_decisions, custom_amazonrobot.executions, custom_amazonrobot.publication_attempts, custom_amazonrobot.pause_barriers, custom_amazonrobot.export_jobs, custom_amazonrobot.audit_events, custom_amazonrobot.idempotency_keys, custom_amazonrobot.sync_checkpoints, custom_amazonrobot.notification_preferences, custom_amazonrobot.notifications, custom_amazonrobot.budget_envelopes, custom_amazonrobot.budget_reservations, custom_amazonrobot.knowledge_rules, custom_amazonrobot.usage_events, custom_amazonrobot.schema_migrations FROM anon';
    END IF;
END $$;

REVOKE ALL ON custom_amazonrobot.products, custom_amazonrobot.cases, custom_amazonrobot.tasks, custom_amazonrobot.evidences, custom_amazonrobot.proposals, custom_amazonrobot.proposal_evidence_refs, custom_amazonrobot.approval_decisions, custom_amazonrobot.executions, custom_amazonrobot.publication_attempts, custom_amazonrobot.pause_barriers, custom_amazonrobot.export_jobs, custom_amazonrobot.audit_events, custom_amazonrobot.idempotency_keys, custom_amazonrobot.sync_checkpoints, custom_amazonrobot.notification_preferences, custom_amazonrobot.notifications, custom_amazonrobot.budget_envelopes, custom_amazonrobot.budget_reservations, custom_amazonrobot.knowledge_rules, custom_amazonrobot.usage_events, custom_amazonrobot.schema_migrations FROM PUBLIC;
