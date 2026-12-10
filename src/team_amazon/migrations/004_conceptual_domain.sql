-- Conceptual domain normalization, multi-context registry, persistent orchestrator,
-- and executable autonomy support in custom_amazonrobot only (Pontos 4, 5, 6).

CREATE TABLE IF NOT EXISTS custom_amazonrobot.operations (
    id text PRIMARY KEY,
    name text NOT NULL,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','paused','archived')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.accounts (
    id text NOT NULL,
    operation_id text NOT NULL,
    display_name text NOT NULL,
    seller_id text NOT NULL,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','archived')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (operation_id, id)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.operation_contexts (
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    account_name text NOT NULL,
    marketplace_name text NOT NULL,
    currency text NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    timezone text NOT NULL DEFAULT 'UTC',
    language text NOT NULL DEFAULT 'en_US',
    active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (operation_id, account_id, marketplace_id)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.connections (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    provider text NOT NULL,
    read_mode text NOT NULL DEFAULT 'unavailable',
    write_mode text NOT NULL DEFAULT 'not_supported',
    secret_ref text,
    status text NOT NULL DEFAULT 'pending',
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    verified_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, provider)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.catalog_items (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    asin text NOT NULL,
    title text,
    brand text,
    product_type text,
    category text,
    observed_snapshot jsonb NOT NULL DEFAULT '{}'::jsonb,
    observed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, asin)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.seller_offers (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    product_id uuid,
    catalog_item_id uuid,
    sku text NOT NULL,
    asin text,
    fulfillment_channel text NOT NULL DEFAULT 'FBM',
    state text NOT NULL DEFAULT 'declared',
    price numeric(20,4),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    quantity integer,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, sku)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.listing_versions (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    product_id uuid,
    sku text NOT NULL,
    stage text NOT NULL CHECK (stage IN ('observed','draft','approved','published','pending')),
    revision integer NOT NULL DEFAULT 1 CHECK (revision > 0),
    base_version text,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    diff jsonb NOT NULL DEFAULT '{}'::jsonb,
    proposal_id uuid,
    approval_id uuid,
    publication_attempt_id uuid,
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.assets (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    product_id uuid,
    asset_type text NOT NULL CHECK (asset_type IN ('image','video','aplus','custom_template')),
    stage text NOT NULL CHECK (stage IN ('brief','produced','validated','published')),
    url_or_ref text NOT NULL,
    evidence_id uuid,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.product_facts (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    product_id uuid NOT NULL,
    attribute text NOT NULL,
    value jsonb,
    origin text NOT NULL,
    status text NOT NULL CHECK (status IN ('declared','observed','inferred','confirmed','disputed','expired','suggested')),
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, account_id, marketplace_id, product_id, attribute, origin)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.hypotheses (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    case_id uuid,
    product_id uuid,
    statement text NOT NULL,
    classification text NOT NULL DEFAULT 'hypothesis' CHECK (classification IN ('observed','inferred','hypothesis','confirmed','disputed','unavailable')),
    explanation text,
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.verification_records (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    case_id uuid,
    target_type text NOT NULL,
    target_id text NOT NULL,
    outcome text NOT NULL,
    observed_before jsonb NOT NULL DEFAULT '{}'::jsonb,
    observed_after jsonb NOT NULL DEFAULT '{}'::jsonb,
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    verified_by text NOT NULL,
    verified_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.cost_models (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    product_id uuid NOT NULL,
    sku text,
    revision integer NOT NULL DEFAULT 1 CHECK (revision > 0),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    cogs numeric(20,4),
    fba_fee numeric(20,4),
    referral_pct numeric(10,4),
    shipping numeric(20,4),
    other_costs numeric(20,4),
    net_margin numeric(10,4),
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.campaigns (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    external_campaign_id text,
    product_id uuid,
    name text NOT NULL,
    channel text NOT NULL DEFAULT 'sponsored_products',
    status text NOT NULL DEFAULT 'draft',
    daily_budget numeric(20,4),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.experiments (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    product_id uuid,
    hypothesis text NOT NULL,
    design text NOT NULL,
    primary_metric text NOT NULL,
    status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','authorized','running','stopped','completed','cancelled')),
    guardrails jsonb NOT NULL DEFAULT '[]'::jsonb,
    decision_rules jsonb NOT NULL DEFAULT '[]'::jsonb,
    evaluation jsonb,
    decision jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.metric_series (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    product_id uuid,
    sku text,
    metric_name text NOT NULL,
    period_start date NOT NULL,
    period_end date NOT NULL,
    value numeric(20,6),
    currency text,
    coverage text NOT NULL DEFAULT 'observed',
    evidence_id uuid,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.orchestrator_sessions (
    id uuid PRIMARY KEY,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    command_id text NOT NULL,
    objective text NOT NULL,
    intent text NOT NULL,
    status text NOT NULL DEFAULT 'completed',
    response jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (operation_id, command_id)
);

CREATE TABLE IF NOT EXISTS custom_amazonrobot.orchestrator_plans (
    id uuid PRIMARY KEY,
    session_id uuid NOT NULL REFERENCES custom_amazonrobot.orchestrator_sessions(id) ON DELETE CASCADE,
    operation_id text NOT NULL,
    account_id text NOT NULL,
    marketplace_id text NOT NULL,
    tasks jsonb NOT NULL DEFAULT '[]'::jsonb,
    conflicts jsonb NOT NULL DEFAULT '[]'::jsonb,
    status text NOT NULL DEFAULT 'planned',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE custom_amazonrobot.executions
    ADD COLUMN IF NOT EXISTS autonomy_rule_id uuid;
ALTER TABLE custom_amazonrobot.executions
    DROP CONSTRAINT IF EXISTS executions_mode_check;
ALTER TABLE custom_amazonrobot.executions
    ADD CONSTRAINT executions_mode_check CHECK (mode IN ('assisted','simulated','autonomous'));

CREATE INDEX IF NOT EXISTS metric_series_scope_idx
    ON custom_amazonrobot.metric_series(operation_id, account_id, marketplace_id, period_end DESC);
CREATE INDEX IF NOT EXISTS listing_versions_scope_idx
    ON custom_amazonrobot.listing_versions(operation_id, account_id, marketplace_id, sku, created_at DESC);
CREATE INDEX IF NOT EXISTS orchestrator_sessions_scope_idx
    ON custom_amazonrobot.orchestrator_sessions(operation_id, account_id, marketplace_id, created_at DESC);

ALTER TABLE custom_amazonrobot.operations ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_amazonrobot.operations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS operation_scope ON custom_amazonrobot.operations;
CREATE POLICY operation_scope ON custom_amazonrobot.operations
    USING (id = custom_amazonrobot.scope_value('app.operation_id'))
    WITH CHECK (id = custom_amazonrobot.scope_value('app.operation_id'));

ALTER TABLE custom_amazonrobot.accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_amazonrobot.accounts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS operation_scope ON custom_amazonrobot.accounts;
CREATE POLICY operation_scope ON custom_amazonrobot.accounts
    USING (operation_id = custom_amazonrobot.scope_value('app.operation_id'))
    WITH CHECK (operation_id = custom_amazonrobot.scope_value('app.operation_id'));

DO $$
DECLARE tbl text;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'operation_contexts','connections','catalog_items','seller_offers',
        'listing_versions','assets','product_facts','hypotheses',
        'verification_records','cost_models','campaigns','experiments',
        'metric_series','orchestrator_sessions','orchestrator_plans'
    ]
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
