-- Allow an already authenticated operation member to discover active account /
-- marketplace contexts in that operation. Writes remain exact-scope only.

ALTER TABLE custom_amazonrobot.operation_contexts ENABLE ROW LEVEL SECURITY;
ALTER TABLE custom_amazonrobot.operation_contexts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS operation_discovery ON custom_amazonrobot.operation_contexts;
CREATE POLICY operation_discovery ON custom_amazonrobot.operation_contexts
    FOR SELECT
    USING (operation_id = custom_amazonrobot.scope_value('app.operation_id'));
