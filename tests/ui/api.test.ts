import { describe, expect, it, vi } from 'vitest';
import { ApiClient, ApiError } from '../../app/ui/api';

describe('cliente API da UI', () => {
  it('envia o token somente no login e usa sessão em memória depois', async () => {
    const calls: Array<{ input: RequestInfo | URL; init?: RequestInit }> = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input, init });
      if (String(input).endsWith('/session')) return new Response(JSON.stringify({ session_token: 'session-only', display_name: 'Gestor', contexts: [{ account_id: 'a1', marketplace_id: 'br', account_name: 'Conta', marketplace_name: 'Brasil', permission: 'operate', currency: 'BRL', timezone: 'UTC' }] }), { status: 200, headers: { 'Content-Type': 'application/json' } });
      return new Response(JSON.stringify({ cards: [], products: [], cases: [], tasks: [], proposals: [] }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    });
    const client = new ApiClient('/api', fetcher);
    const session = await client.login('AUTHORITY_TEST_ONLY');
    await client.dashboard(session.contexts[0]);
    expect(calls[0].init?.body).toContain('AUTHORITY_TEST_ONLY');
    expect(new Headers(calls[1].init?.headers).get('authorization')).toBe('Bearer session-only');
    expect(String(calls[1].init?.body ?? '')).not.toContain('AUTHORITY_TEST_ONLY');
  });

  it('mantém modo honesto quando API está indisponível', async () => {
    const client = new ApiClient('/api', async () => { throw new TypeError('offline'); });
    await expect(client.login('AUTHORITY_TEST_ONLY')).rejects.toMatchObject<ApiError>({ code: 'offline', status: 0 });
  });

  it('mantém a identidade de métricas sem id entre refreshes', async () => {
    const fetcher = vi.fn(async () => new Response(JSON.stringify({ cards: [{ label: 'Sessões', period: '2026-12', value: 10, state: 'ready' }] }), { status: 200 }));
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const first = await client.dashboard(context);
    const second = await client.dashboard(context);
    expect(first.metrics[0].id).toBe('Sessões:2026-12');
    expect(second.metrics[0].id).toBe(first.metrics[0].id);
  });

  it('usa os envelopes de diagnóstico e conversa do backend', async () => {
    const calls: Array<{ input: RequestInfo | URL; init?: RequestInit }> = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input, init });
      if (String(input).endsWith('/diagnostics/run')) return new Response(JSON.stringify({ status: 'waiting_data', case_id: 'case-1', missing_data: ['source'], evidence: [{ id: 'ev-diagnostic-1' }] }), { status: 200 });
      return new Response(JSON.stringify({ status: 'answered', message: 'Resposta persistida.' }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    await client.login('AUTHORITY_TEST_ONLY').catch(() => undefined);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const diagnosis = await client.diagnose(context, { productId: 'p1', objective: 'Investigar' });
    await client.conversation(context, 'Quais fontes?', 'command-1');
    const diagnosisBody = JSON.parse(String(calls.find((item) => String(item.input).endsWith('/diagnostics/run'))?.init?.body));
    const conversationBody = JSON.parse(String(calls.find((item) => String(item.input).endsWith('/conversation'))?.init?.body));
    expect(diagnosisBody.specialty).toBe('orchestrator');
    expect(diagnosisBody.payload.product_id).toBe('p1');
    expect(diagnosis.evidenceIds).toEqual(['ev-diagnostic-1']);
    expect(conversationBody.message).toBe('Quais fontes?');
    expect(conversationBody.command_id).toBe('command-1');
  });

  it('normaliza importação e draft editorial aninhado', async () => {
    const fetcher = vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).endsWith('/amazon/import')) return new Response(JSON.stringify({ imported_count: 1, products: [{ id: 'p1', name: 'Produto', marketplace_id: 'br' }] }), { status: 200 });
      return new Response(JSON.stringify({ draft: { title: 'Título revisável', bullet_points: ['Ponto 1'], description: 'Descrição', backend_search_terms: 'termos', missing_data: ['imagem'], review_warnings: ['validar alegação'] } }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    await client.login('AUTHORITY_TEST_ONLY').catch(() => undefined);
    const imported = await client.importAmazon(context);
    const draft = await client.listingDraft(context, 'p1');
    expect(imported.importedCount).toBe(1);
    expect(imported.products[0].id).toBe('p1');
    expect(draft.title).toBe('Título revisável');
    expect(draft.missingData).toEqual(['imagem']);
  });

  it('consulta status seguro das conexões e recomendações por produto', async () => {
    const calls: string[] = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL) => {
      calls.push(String(input));
      if (String(input).includes('/integrations/status')) return new Response(JSON.stringify({ amazon: { configured: true, mode: 'read_only', last_import_at: '2026-12-08T10:00:00Z', sync_status: 'partial', has_more: true, items_seen: 15, last_error_code: null }, openai: { configured: true }, database: { connected: true } }), { status: 200 });
      return new Response(JSON.stringify({ recommendations: [{ area: 'ads', status: 'blocked', rationale: ['Cobertura insuficiente'], blockers: ['evidência'], required_evidence: ['métrica'], evidence_refs: ['ev-1'], next_step: 'Importar dados', side_effects: [] }] }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const integrations = await client.integrationStatus(context);
    const recommendations = await client.recommendations(context, 'p1');
    expect(integrations.amazon.mode).toBe('read_only');
    expect(integrations.amazon.syncStatus).toBe('partial');
    expect(integrations.amazon.hasMore).toBe(true);
    expect(integrations.amazon.itemsSeen).toBe(15);
    expect(integrations.database.connected).toBe(true);
      expect(recommendations[0].status).toBe('blocked');
    expect(recommendations[0].blockers).toEqual(['evidência']);
    expect(recommendations[0].evidenceRefs).toEqual(['ev-1']);
    expect(calls[0]).toContain('/integrations/status?');
    expect(calls[0]).toContain('operation_id=op-1');
    expect(calls[0]).toContain('account_id=a1');
    expect(calls[0]).toContain('marketplace_id=br');
  });

  it('envia relatório normalizado e preserva resultado de importação', async () => {
    let body = '';
    const fetcher = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      body = String(init?.body ?? '');
      return new Response(JSON.stringify({ status: 'imported', evidence_id: 'ev-report-1', rows_count: 2, period: { start: '2026-12-01', end: '2026-12-02' }, warnings: ['Cobertura parcial'] }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const result = await client.importReport(context, 'sku,date,sessions,page_views,orders\nSKU-1,2026-12-01,10,20,2', 'dados.csv');
    expect(result).toMatchObject({ status: 'imported', evidenceId: 'ev-report-1', rowsCount: 2, period: '2026-12-01 a 2026-12-02', warnings: ['Cobertura parcial'] });
    expect(JSON.parse(body)).toMatchObject({ name: 'dados.csv', csv_text: expect.stringContaining('SKU-1'), context: { operation_id: 'op-1' } });
  });

  it('valida prévia, checksum e duplicata de relatório', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown> });
      if (String(input).endsWith('/reports/preview')) return new Response(JSON.stringify({ status: 'valid', rows_count: 1, period: { start: '2026-12-01', end: '2026-12-01' }, checksum: 'b'.repeat(64), duplicate: true, preview_rows: [{ sku: 'SKU-1', date: '2026-12-01', sessions: 2 }], warnings: [] }), { status: 200 });
      return new Response(JSON.stringify({ status: 'duplicate', evidence_id: 'ev-old', rows_count: 1, accepted_count: 0, duplicate: true, period: { start: '2026-12-01', end: '2026-12-01' }, checksum: 'b'.repeat(64), warnings: [] }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const preview = await client.previewReport(context, 'sku,date,sessions\nSKU-1,2026-12-01,2', 'dados.csv');
    const imported = await client.importReport(context, 'sku,date,sessions\nSKU-1,2026-12-01,2', 'dados.csv', preview.checksum ?? undefined);
    expect(preview).toMatchObject({ status: 'valid', rowsCount: 1, period: '2026-12-01 a 2026-12-01', checksum: 'b'.repeat(64), duplicate: true });
    expect(preview.previewRows[0].sku).toBe('SKU-1');
    expect(imported).toMatchObject({ status: 'duplicate', acceptedCount: 0, duplicate: true, evidenceId: 'ev-old' });
    expect(calls[1].body.expected_checksum).toBe('b'.repeat(64));
  });

  it('aprova somente a revisão selecionada com hash e contexto', async () => {
    let requestUrl = '';
    let requestBody: Record<string, unknown> = {};
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      requestUrl = String(input);
      requestBody = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>;
      return new Response(JSON.stringify({ id: 'proposal-real', revision: 3, status: 'approved' }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'approve' as const };
    const result = await client.approveProposal(context, 'proposal-real', 3, 'a'.repeat(64));
    expect(requestUrl).toContain('/proposals/proposal-real/approve');
    expect(requestBody).toMatchObject({ revision_id: '3', payload_hash: 'a'.repeat(64), context: { operation_id: 'op-1' } });
    expect(result).toMatchObject({ status: 'approved', proposalId: 'proposal-real', revision: 3 });
  });

  it('rejeita ou solicita ajustes somente com motivo, hash e idempotência', async () => {
    const calls: Array<{ url: string; body: Record<string, unknown> }> = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ url: String(input), body: JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown> });
      const isReject = String(input).endsWith('/reject');
      return new Response(JSON.stringify({ id: isReject ? 'decision-reject' : 'decision-changes', proposal_id: 'proposal-real', revision: 3, payload_hash: 'a'.repeat(64), decision: isReject ? 'rejected' : 'changes_requested', reason: calls[calls.length - 1]?.body.reason }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'approve' as const };
    const rejected = await client.rejectProposal(context, 'proposal-real', 3, 'a'.repeat(64), 'Preço não possui fonte verificável.', 'reject-uuid');
    const changes = await client.requestProposalChanges(context, 'proposal-real', 3, 'a'.repeat(64), 'Inclua o atributo obrigatório antes da revisão.', 'changes-uuid');
    expect(rejected).toMatchObject({ decision: 'rejected', proposalId: 'proposal-real', revision: 3 });
    expect(changes).toMatchObject({ decision: 'changes_requested', proposalId: 'proposal-real', revision: 3 });
    expect(calls[0].url).toContain('/proposals/proposal-real/reject');
    expect(calls[1].url).toContain('/proposals/proposal-real/request-changes');
    expect(calls[0].body).toMatchObject({ revision_id: '3', payload_hash: 'a'.repeat(64), reason: 'Preço não possui fonte verificável.', idempotency_key: 'reject-uuid' });
    expect(calls[1].body).toMatchObject({ revision_id: '3', payload_hash: 'a'.repeat(64), reason: 'Inclua o atributo obrigatório antes da revisão.', idempotency_key: 'changes-uuid' });
  });

  it('lista e anexa somente evidências persistidas na revisão e contexto', async () => {
    const calls: Array<{ url: string; body: Record<string, unknown> }> = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ url: String(input), body: JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown> });
      if (String(input).includes('/attachments?')) return new Response(JSON.stringify({ items: [{ evidence_id: 'ev-1', revision: 3, attached_by: 'reviewer' }] }), { status: 200 });
      return new Response(JSON.stringify({ proposal_id: 'proposal-real', revision: 3, evidence_ids: ['ev-1'], attached_count: 1, external_mutation: false }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const listed = await client.proposalEvidence(context, 'proposal-real', 3);
    const attached = await client.attachProposalEvidence(context, 'proposal-real', 3, ['ev-1']);
    expect(listed).toMatchObject([{ id: 'ev-1', access: 'unavailable' }]);
    expect(attached).toMatchObject({ proposalId: 'proposal-real', revision: 3, evidenceIds: ['ev-1'], externalMutation: false });
    expect(calls[0].url).toContain('/proposals/proposal-real/attachments?');
    expect(calls[0].url).toContain('revision_id=3');
    expect(calls[1].body).toMatchObject({ revision_id: 3, evidence_ids: ['ev-1'], context: { operation_id: 'op-1' } });
  });

  it('transiciona tarefa por versão e registra verificação humana', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown> });
      if (String(input).includes('/tasks/')) return new Response(JSON.stringify({ id: 'task-1', title: 'Validar', status: 'completed', version: 4, case_id: 'case-1' }), { status: 200 });
      return new Response(JSON.stringify({ status: 'recorded', evidence_id: 'ev-verification', result: 'passed', verification_kind: 'human_review' }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'approve' as const };
    const task = await client.transitionTask(context, 'task-1', 'completed', 3, ['ev-verification']);
    const verification = await client.verifyCase(context, 'case-1', 'passed', 'Parecer humano com fonte revisada.', ['ev-verification']);
    expect(task).toMatchObject({ id: 'task-1', version: 4, status: 'completed' });
    expect(verification).toMatchObject({ status: 'recorded', evidenceId: 'ev-verification', result: 'passed' });
    expect(calls[0].body).toMatchObject({ expected_version: 3, evidence_ids: ['ev-verification'] });
    expect(calls[1].body).toMatchObject({ result: 'passed', note: 'Parecer humano com fonte revisada.', evidence_refs: ['ev-verification'] });
  });

  it('consulta requisitos de produto com escopo e preserva aviso de validação parcial', async () => {
    let requestUrl = '';
    const fetcher = vi.fn(async (input: RequestInfo | URL) => { requestUrl = String(input); return new Response(JSON.stringify({ status: 'requirements_available', product_id: 'p1', product_type: 'SHOES', required_fields: ['color'], missing_fields: ['color'], schema_version: 'v1', evidence_id: 'ev-type', checked_at: '2026-12-08T12:00:00Z', validation_scope: 'top_level_required_fields', warnings: ['Não valida variações'] }), { status: 200 }); });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const result = await client.productRequirements(context, 'p1');
    expect(requestUrl).toContain('/products/p1/requirements?');
    expect(requestUrl).toContain('operation_id=op-1');
    expect(result).toMatchObject({ status: 'requirements_available', productType: 'SHOES', missingFields: ['color'], evidenceId: 'ev-type', validationScope: 'top_level_required_fields' });
  });

  it('envia custos explícitos por unidade e normaliza cálculo econômico', async () => {
    let requestUrl = '';
    let requestBody: Record<string, unknown> = {};
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => { requestUrl = String(input); requestBody = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>; return new Response(JSON.stringify({ status: 'estimated', result: { total_reported_cost: '12.50', unit_contribution: '7.50', contribution_pct: '37.5', break_even_acos_pct: '20', warnings: ['Estimativa'] }, evidence_id: 'ev-cost' }), { status: 200 }); });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const result = await client.estimateEconomics(context, 'p1', { price: '20.00', unitCost: '0', fees: '2.50', shipping: '5', taxes: '0', packaging: '0', currency: 'BRL', observedOn: '2026-12-08', unit: 'per_item' });
    expect(requestUrl).toContain('/products/p1/economics');
    expect(requestBody).toMatchObject({ inputs: { price: '20.00', unit_cost: '0', fees: '2.50', shipping: '5', taxes: '0', packaging: '0', currency: 'BRL', observed_on: '2026-12-08', unit: 'per_item' } });
    expect(result).toMatchObject({ status: 'estimated', evidenceId: 'ev-cost', result: { totalReportedCost: '12.50', unitContribution: '7.50', contributionPct: '37.5', breakEvenAcosPct: '20' } });
  });

  it('preserva a chave de retry e o checkpoint de sincronização no contrato', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {} });
      if (String(input).endsWith('/products')) return new Response(JSON.stringify({ id: 'p1', name: 'Produto', state: 'observed' }), { status: 200 });
      return new Response(JSON.stringify({ imported_count: 2, has_more: true, products: [] }), { status: 200 });
    });
    const client = new ApiClient('/api', fetcher);
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    await client.createProduct(context, { name: 'Produto', idempotencyKey: 'retry-uuid' });
    const resumed = await client.importAmazon(context);
    const restarted = await client.importAmazon(context, true);
    expect(calls[0].body.idempotency_key).toBe('retry-uuid');
    expect(calls[1].body.restart).toBe(false);
    expect(calls[2].body.restart).toBe(true);
    expect(resumed).toMatchObject({ importedCount: 2, hasMore: true });
    expect(restarted.hasMore).toBe(true);
  });

  it('consulta o dossiê persistido do produto sem inventar atributos', async () => {
    let requestUrl = '';
    const client = new ApiClient('/api', async (input: RequestInfo | URL) => {
      requestUrl = String(input);
      return new Response(JSON.stringify({ id: 'p1', name: 'Produto', asin: 'B0001', sku: 'SKU-1', state: 'observed', currency: 'BRL', attributes: { color: 'azul' }, observed: { source: 'operator' }, archived: false, version: 2, updated_at: '2026-12-09T10:00:00Z' }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const dossier = await client.productDetail(context, 'p1');
    expect(requestUrl).toContain('/products/p1?');
    expect(requestUrl).toContain('operation_id=op-1');
    expect(dossier).toMatchObject({ product: { id: 'p1', asin: 'B0001', sku: 'SKU-1' }, version: 2, currency: 'BRL' });
    expect(dossier.attributes).toEqual({ color: 'azul' });
    expect(dossier.observed).toEqual({ source: 'operator' });
  });

  it('preserva a decisão server-authoritative da proposta', async () => {
    const client = new ApiClient('/api', async () => new Response(JSON.stringify({ generated_at: '2026-12-09T12:00:00Z', proposals: [{ proposal_id: 'proposal-1', revision: 2, status: 'draft', payload_hash: 'a'.repeat(64), can_decide: false, before: { title: 'Antes' }, after: { title: 'Depois' }, evidence_refs: ['ev-attach-1'] }] }), { status: 200 }));
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'admin' as const };
    const dashboard = await client.dashboard(context);
    expect(dashboard.proposals[0].canDecide).toBe(false);
    expect(dashboard.proposals[0].status).toBe('draft');
    expect(dashboard.generatedAt).toBe('2026-12-09T12:00:00Z');
    expect(dashboard.proposals[0].evidence).toMatchObject([{ id: 'ev-attach-1', access: 'unavailable' }]);
  });

  it('consulta e transiciona caso com versão e evidência explícitas', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const client = new ApiClient('/api', async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {} });
      if (String(input).includes('/transition')) return new Response(JSON.stringify({ id: 'case-1', report: 'Baixa visibilidade', hypothesis: 'Cobertura baixa', status: 'completed', version: 3, verified: true }), { status: 200 });
      return new Response(JSON.stringify({ id: 'case-1', report: 'Baixa visibilidade', hypothesis: 'Cobertura baixa', status: 'verification', version: 2, verified: false }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const current = await client.caseDetail(context, 'case-1');
    const updated = await client.transitionCase(context, current.id, 'completed', current.version, true);
    expect(current).toMatchObject({ id: 'case-1', title: 'Baixa visibilidade', version: 2, verified: false });
    expect(updated).toMatchObject({ status: 'completed', version: 3, verified: true });
    expect(calls[1].body).toMatchObject({ status: 'completed', expected_version: 2, evidence: true, context: { operation_id: 'op-1' } });
  });

  it('consulta histórico de aprovação e envia revogação com motivo/idempotência', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const client = new ApiClient('/api', async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {} });
      if (String(input).includes('/approvals')) return new Response(JSON.stringify({ items: [{ id: 'decision-1', proposal_id: 'proposal-1', revision: 2, payload_hash: 'a'.repeat(64), decision: 'approved', actor_id: 'reviewer-1', reason: 'Validado', created_at: '2026-12-09T10:00:00Z' }] }), { status: 200 });
      return new Response(JSON.stringify({ id: 'decision-2', proposal_id: 'proposal-1', revision: 2, payload_hash: 'a'.repeat(64), decision: 'revoked', actor_id: 'reviewer-1', reason: 'Evidência revogada', created_at: '2026-12-09T11:00:00Z' }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'approve' as const };
    const history = await client.proposalApprovals(context, 'proposal-1');
    const revoked = await client.revokeProposal(context, 'proposal-1', 2, 'Evidência revogada', 'revoke-uuid');
    expect(history[0]).toMatchObject({ proposalId: 'proposal-1', decision: 'approved', actorId: 'reviewer-1' });
    expect(revoked).toMatchObject({ proposalId: 'proposal-1', decision: 'revoked' });
    expect(calls[1].body).toMatchObject({ revision_id: '2', reason: 'Evidência revogada', idempotency_key: 'revoke-uuid' });
  });

  it('revalida despacho da revisão exata sem executar ação externa', async () => {
    let body: Record<string, unknown> = {};
    const client = new ApiClient('/api', async (_input: RequestInfo | URL, init?: RequestInit) => { body = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>; return new Response(JSON.stringify({ status: 'allowed', external_execution: false, approval: { id: 'decision-1', proposal_id: 'proposal-1', revision: 2, payload_hash: 'a'.repeat(64), decision: 'approved' } }), { status: 200 }); });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'approve' as const };
    const result = await client.checkProposalDispatch(context, 'proposal-1', 2, { title: 'Depois' });
    expect(result).toMatchObject({ status: 'allowed', externalExecution: false, approval: { decision: 'approved', revision: 2 } });
    expect(body).toMatchObject({ revision_id: '2', payload: { title: 'Depois' }, context: { operation_id: 'op-1' } });
  });

  it('consulta histórico de relatórios e auditoria com cursor opaco contextual', async () => {
    const calls: string[] = [];
    const client = new ApiClient('/api', async (input: RequestInfo | URL) => {
      calls.push(String(input));
      if (String(input).includes('/reports/history')) return new Response(JSON.stringify({ items: [{ evidence_id: 'ev-r1', name: 'relatorio.csv', checksum: 'b'.repeat(64), period: { start: '2026-12-01', end: '2026-12-02' }, rows_count: 2, coverage: 'partial', warnings: ['Cobertura parcial'], collected_at: '2026-12-09T10:00:00Z' }] }), { status: 200 });
      if (String(input).includes('/audit/')) return new Response(JSON.stringify({ id: 'audit-1', actor_id: 'reviewer-1', actor_type: 'human', action: 'proposal:approve', object_type: 'proposal', object_id: 'p1', result: 'recorded', correlation_id: 'corr-1', metadata: { external_execution: false }, occurred_at: '2026-12-09T10:01:00Z', references: [{ id: 'ev-r1', access: 'available' }] }), { status: 200 });
      return new Response(JSON.stringify({ items: [{ id: 'audit-1', actor_id: 'reviewer-1', action: 'proposal:approve', object_type: 'proposal', object_id: 'p1', result: 'recorded', metadata: {}, occurred_at: '2026-12-09T10:01:00Z' }], next_cursor: 'opaque-next', coverage: 'complete' }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const reports = await client.reportHistory(context);
    const page = await client.auditPage(context, { limit: 10, result: 'recorded', objectType: 'proposal' });
    const detail = await client.auditDetail(context, 'audit-1');
    expect(reports[0]).toMatchObject({ evidenceId: 'ev-r1', period: '2026-12-01 a 2026-12-02', coverage: 'partial' });
    expect(page).toMatchObject({ nextCursor: 'opaque-next', coverage: 'complete' });
    expect(detail.references[0]).toMatchObject({ id: 'ev-r1', access: 'available' });
    expect(calls[1]).toContain('result=recorded');
    expect(calls[1]).toContain('object_type=proposal');
  });

  it('envia comparação operacional ao servidor e preserva limitações', async () => {
    let body: Record<string, unknown> = {};
    const client = new ApiClient('/api', async (_input: RequestInfo | URL, init?: RequestInit) => {
      body = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>;
      return new Response(JSON.stringify({ status: 'inconclusive', report_id: 'ev-r1', context: { account_id: 'a1' }, period: { from: '2026-12-01', to: '2026-12-02' }, metric_ref: 'orders', quality: { status: 'inconclusive' }, comparison: { classification: 'inconclusive', missing_data: ['currency'] }, evidence_refs: ['ev-r1'], coverage: 'partial', limitations: ['missing currency'], causal_claim: false, external_mutation: 'not_executed' }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const result = await client.compareReports(context, { reportId: 'ev-r1', period: { from: '2026-12-01', to: '2026-12-02' }, baseline: { orders: 1 }, current: { orders: 2 }, metricRef: 'orders', evidenceRefs: ['ev-r1'] });
    expect(result).toMatchObject({ status: 'inconclusive', metricRef: 'orders', coverage: 'partial', causalClaim: false, limitations: ['missing currency'] });
    expect(body).toMatchObject({ report_id: 'ev-r1', metric_ref: 'orders', evidence_refs: ['ev-r1'], context: { operation_id: 'op-1' } });
  });

  it('consulta prévia de exposição Ads sem declarar mutação externa', async () => {
    let body: Record<string, unknown> = {};
    const client = new ApiClient('/api', async (_input: RequestInfo | URL, init?: RequestInit) => {
      body = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>;
      return new Response(JSON.stringify({ snapshot: { status: 'estimated', available_exposure: '10.00' }, freshness: { status: 'stale', reasons: ['policy_changed'], increase_blocked: true }, source: 'operator_input', external_mutation: false, formula: 'limit - observed_spend - reservations - pending_estimate - safety_margin' }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const result = await client.adsExposurePreview(context, { period: { from: '2026-12-01', to: '2026-12-02' }, limit: '100.00', observedSpend: '50.00', pendingEstimates: [], reservations: [], safetyMargin: '5.00', calculatedAt: '2026-12-09T10:00:00Z', policyRevision: 'policy-1', observedSpendStatus: 'known', nativeLimitVerified: false, currentPolicyRevision: 'policy-2', spendAgeSeconds: 400, toleranceSeconds: 300 });
    expect(result).toMatchObject({ source: 'operator_input', externalMutation: false, snapshot: { status: 'estimated' }, freshness: { status: 'stale' } });
    expect(body).toMatchObject({ observed_spend: '50.00', observed_spend_status: 'known', native_limit_verified: false, context: { operation_id: 'op-1' } });
  });

  it('consulta consumo atribuído e mantém custo ausente como indisponível', async () => {
    let input = '';
    const client = new ApiClient('/api', async (request: RequestInfo | URL) => { input = String(request); return new Response(JSON.stringify({ items: [{ id: 'usage-1', task_id: 'task-1', agent_id: 'agent-1', units: '12', currency: 'BRL', cost: null, cost_status: 'unknown', period: '2026-12', cost_available: false, external_mutation: false }], summary: { units: '12', total_cost: null, currency: 'BRL', cost_status: 'unknown', cost_available: false, missing_cost_count: 1, cost_domain: 'ai', ads_excluded: true }, permissions: { actor: 'operator-1', scope: { account_id: 'a1' } }, external_mutation: false }), { status: 200 }); });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const page = await client.usage(context, { taskId: 'task-1', period: '2026-12', limit: 100 });
    expect(page).toMatchObject({ summary: { costAvailable: false, missingCostCount: 1, adsExcluded: true }, items: [{ taskId: 'task-1', cost: null, costAvailable: false }] });
    expect(input).toContain('/usage?operation_id=op-1&account_id=a1&marketplace_id=br&task_id=task-1&period=2026-12&limit=100');
  });

  it('prepara, envia e reconcilia execução assistida por versão', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const client = new ApiClient('/api', async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {} });
      if (String(input).includes('/executions/prepare')) return new Response(JSON.stringify({ id: 'exec-1', proposal_id: 'p1', revision: 2, payload: { title: 'Depois' }, payload_hash: 'a'.repeat(64), status: 'prepared', mode: 'assisted', version: 1 }), { status: 200 });
      if (String(input).includes('/executions?')) return new Response(JSON.stringify({ items: [{ id: 'exec-1', proposal_id: 'p1', revision: 2, payload: { title: 'Depois' }, payload_hash: 'a'.repeat(64), status: 'prepared', mode: 'assisted', version: 1 }] }), { status: 200 });
      if (String(input).includes('/send')) return new Response(JSON.stringify({ id: 'exec-1', proposal_id: 'p1', revision: 2, payload: { title: 'Depois' }, payload_hash: 'a'.repeat(64), status: 'sent_assisted', mode: 'assisted', version: 2 }), { status: 200 });
      return new Response(JSON.stringify({ id: 'exec-1', proposal_id: 'p1', revision: 2, payload: { title: 'Depois' }, payload_hash: 'a'.repeat(64), status: 'unknown', mode: 'assisted', version: 3, verification: { note: 'Ainda não reconciliado' } }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const prepared = await client.prepareExecution(context, 'p1', 2, { title: 'Depois' }, 'prepare-uuid');
    const executions = await client.executions(context, 'p1');
    const sent = await client.sendExecution(context, executions[0].id, executions[0].version, 'send-uuid');
    const reconciled = await client.reconcileExecution(context, sent.id, sent.version, 'unknown', undefined, { note: 'Ainda não reconciliado' });
    expect(prepared).toMatchObject({ proposalId: 'p1', status: 'prepared', version: 1 });
    expect(executions[0]).toMatchObject({ proposalId: 'p1', status: 'prepared', version: 1 });
    expect(sent.status).toBe('sent_assisted');
    expect(reconciled).toMatchObject({ status: 'unknown', version: 3 });
    expect(calls[0].body).toMatchObject({ proposal_id: 'p1', revision_id: '2', idempotency_key: 'prepare-uuid', mode: 'assisted' });
    expect(calls[2].body).toMatchObject({ expected_version: 1, idempotency_key: 'send-uuid' });
    expect(calls[3].body).toMatchObject({ expected_version: 2, outcome: 'unknown', verification: { note: 'Ainda não reconciliado' } });
  });

  it('consulta e atualiza barreira de pausa com versão esperada', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const client = new ApiClient('/api', async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {} });
      if (String(input).endsWith('/pause?account_id=a1&marketplace_id=br&operation_id=op-1')) return new Response(JSON.stringify({ operation_id: 'op-1', account_id: 'a1', marketplace_id: 'br', status: 'running', generation: 0, version: 1 }), { status: 200 });
      if (String(input).includes('/pause/request')) return new Response(JSON.stringify({ operation_id: 'op-1', account_id: 'a1', marketplace_id: 'br', status: 'requested', generation: 0, version: 2, requested_by: 'reviewer-1', reason: 'Retenção preventiva' }), { status: 200 });
      if (String(input).includes('/pause/confirm')) return new Response(JSON.stringify({ operation_id: 'op-1', account_id: 'a1', marketplace_id: 'br', status: 'paused', generation: 1, version: 3, requested_by: 'reviewer-1', reason: 'Retenção preventiva' }), { status: 200 });
      return new Response(JSON.stringify({ operation_id: 'op-1', account_id: 'a1', marketplace_id: 'br', status: 'running', generation: 2, version: 4 }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'approve' as const };
    const initial = await client.pauseState(context);
    const requested = await client.requestPause(context, 'Retenção preventiva');
    const confirmed = await client.confirmPause(context, requested.version);
    const resumed = await client.resumePause(context, confirmed.version);
    expect(initial.status).toBe('running');
    expect(requested).toMatchObject({ status: 'requested', version: 2 });
    expect(confirmed).toMatchObject({ status: 'paused', version: 3 });
    expect(resumed).toMatchObject({ status: 'running', generation: 2, version: 4 });
    expect(calls[1].body).toMatchObject({ reason: 'Retenção preventiva', context: { operation_id: 'op-1' } });
    expect(calls[2].body).toMatchObject({ expected_version: 2 });
    expect(calls[3].body).toMatchObject({ expected_version: 3 });
  });

  it('consulta notificações persistidas, marca leitura e salva preferências versionadas', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const client = new ApiClient('/api', async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {} });
      if (String(input).includes('/notifications/preferences') && init?.method === 'PUT') return new Response(JSON.stringify({ channels: { internal: true, email: false }, requested_channels: { internal: true, email: true }, frequency: 'digest', quiet_hours: {}, pending_reasons: [{ channel: 'email', reason: 'pending' }], version: 2 }), { status: 200 });
      if (String(input).includes('/notifications/preferences')) return new Response(JSON.stringify({ channels: { internal: true }, requested_channels: { internal: true, email: false }, frequency: 'immediate', quiet_hours: {}, pending_reasons: [], version: 1 }), { status: 200 });
      if (String(input).includes('/read')) return new Response(JSON.stringify({ id: 'n1', event_id: 'ev-1', event_type: 'approval_pending', severity: 'warning', title: 'Revisão', object_ref: 'proposal:p1', read: true, read_at: '2026-12-09T12:00:00Z', delivery_status: 'internal', version: 2 }), { status: 200 });
      return new Response(JSON.stringify({ items: [{ id: 'n1', event_id: 'ev-1', event_type: 'approval_pending', severity: 'warning', title: 'Revisão', object_ref: 'proposal:p1', read: false, delivery_status: 'internal', delivery_attempts: 0, evidence_refs: ['ev-1'], version: 1 }], next_cursor: null, total: 1 }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const page = await client.notifications(context, { unread: true, limit: 10 });
    const read = await client.markNotificationRead(context, 'n1', 1);
    const prefs = await client.notificationPreferences(context);
    const saved = await client.updateNotificationPreferences(context, { channels: { internal: true, email: true }, frequency: 'digest', quietHours: {}, expectedVersion: prefs.version });
    expect(page).toMatchObject({ total: 1, items: [{ id: 'n1', read: false, evidenceRefs: ['ev-1'] }] });
    expect(read).toMatchObject({ id: 'n1', read: true, version: 2 });
    expect(saved).toMatchObject({ frequency: 'digest', version: 2, pendingReasons: [{ channel: 'email' }] });
    expect(calls[0].input).toContain('unread=true');
    expect(calls[1].body).toMatchObject({ expected_version: 1, context: { operation_id: 'op-1' } });
    expect(calls[3].body).toMatchObject({ frequency: 'digest', expected_version: 1, channels: { email: true } });
  });

  it('cria e baixa exportação de execuções com idempotência e escopo', async () => {
    const calls: Array<{ input: string; body: Record<string, unknown> }> = [];
    const client = new ApiClient('/api', async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ input: String(input), body: init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {} });
      if (String(input).includes('/exports/executions')) return new Response(JSON.stringify({ id: 'export-1', kind: 'executions', checksum: 'c'.repeat(64), expires_at: '2026-12-09T13:00:00Z', payload: { items: [{ id: 'e1' }] } }), { status: 201 });
      if (String(input).includes('/metadata')) return new Response(JSON.stringify({ id: 'export-1', kind: 'executions', checksum: 'c'.repeat(64), created_by: 'operator-1', created_at: '2026-12-09T12:00:00Z', expires_at: '2026-12-09T13:00:00Z', schema: 'team_amazon.execution_export.v1', item_count: 1, coverage: 'complete' }), { status: 200 });
      return new Response(JSON.stringify({ id: 'export-1', kind: 'executions', checksum: 'c'.repeat(64), created_by: 'operator-1', expires_at: '2026-12-09T13:00:00Z', payload: { schema: 'team_amazon.execution_export.v1', items: [{ id: 'e1' }] } }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const created = await client.createExecutionExport(context, 300, 'export-key');
    const metadata = await client.getExecutionExportMetadata(context, created.id);
    const exported = await client.getExecutionExport(context, created.id);
    expect(created).toMatchObject({ id: 'export-1', kind: 'executions', itemCount: 1 });
    expect(metadata).toMatchObject({ id: 'export-1', checksum: 'c'.repeat(64), itemCount: 1, coverage: 'complete' });
    expect(exported).toMatchObject({ id: 'export-1', checksum: 'c'.repeat(64), payload: { schema: 'team_amazon.execution_export.v1' } });
    expect(calls[0].body).toMatchObject({ ttl_seconds: 300, idempotency_key: 'export-key', context: { operation_id: 'op-1' } });
    expect(calls[1].input).toContain('/exports/export-1/metadata?account_id=a1');
    expect(calls[2].input).toContain('/exports/export-1?account_id=a1');
  });

  it('cria exportação de relatório com escopo e idempotência', async () => {
    let body: Record<string, unknown> = {};
    const client = new ApiClient('/api', async (_input: RequestInfo | URL, init?: RequestInit) => { body = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>; return new Response(JSON.stringify({ id: 'report-export-1', kind: 'reports', checksum: 'd'.repeat(64), expires_at: '2026-12-09T13:00:00Z' }), { status: 201 }); });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const created = await client.createReportExport(context, { report_id: 'ev-r1', context: { operation_id: 'op-1', account_id: 'a1', marketplace_id: 'br' }, period: { from: '2026-12-01', to: '2026-12-02' } }, 300, 'report-export-key');
    expect(created).toMatchObject({ id: 'report-export-1', kind: 'reports', checksum: 'd'.repeat(64) });
    expect(body).toMatchObject({ ttl_seconds: 300, idempotency_key: 'report-export-key', report: { report_id: 'ev-r1' }, context: { operation_id: 'op-1' } });
  });

  it('converte validação FastAPI 422 em mensagem legível com localização', async () => {
    const client = new ApiClient('/api', async () => new Response(JSON.stringify({ detail: [{ loc: ['body', 'inputs', 'price'], msg: 'valor inválido', type: 'value_error' }] }), { status: 422 }));
    await expect(client.login('AUTHORITY_TEST_ONLY')).rejects.toMatchObject({ status: 422, message: 'valor inválido (body.inputs.price)' });
  });

  it('prepara prévia de entrega sem disparar canal externo', async () => {
    let request: Record<string, unknown> = {};
    const client = new ApiClient('/api', async (input: RequestInfo | URL, init?: RequestInit) => {
      request = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>;
      expect(String(input)).toContain('/notifications/n1/delivery-preview');
      return new Response(JSON.stringify({ status: 'suppressed', reason: 'channel_not_configured', notification_id: 'n1', recipient_id: 'actor-1', channel: 'email', content: null }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const preview = await client.prepareNotificationDelivery(context, 'n1', 'email');
    expect(preview).toMatchObject({ status: 'suppressed', reason: 'channel_not_configured', channel: 'email' });
    expect(request).toMatchObject({ channel: 'email', context: { operation_id: 'op-1', account_id: 'a1', marketplace_id: 'br' } });
  });

  it('reconcilia retorno de entrega com a versão esperada', async () => {
    let request: Record<string, unknown> = {};
    const client = new ApiClient('/api', async (_input: RequestInfo | URL, init?: RequestInit) => {
      request = JSON.parse(String(init?.body ?? '{}')) as Record<string, unknown>;
      return new Response(JSON.stringify({ id: 'n1', delivery_status: 'unknown', delivery_attempts: 2, version: 4, event_id: 'e1', event_type: 'notice', severity: 'notice', title: 'Aviso', object_ref: 'case:1', read: false, evidence_refs: [], reconciliation: { status: 'unknown', retry: 'reconcile_first', notification_id: 'n1' } }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const result = await client.reconcileNotificationDelivery(context, 'n1', null, 3);
    expect(result).toMatchObject({ item: { id: 'n1', deliveryStatus: 'unknown', version: 4 }, reconciliation: { status: 'unknown', retry: 'reconcile_first' } });
    expect(request).toMatchObject({ provider_status: null, expected_version: 3, context: { operation_id: 'op-1' } });
  });

  it('preserva cursor de notificações para paginação server-side', async () => {
    const client = new ApiClient('/api', async (input: RequestInfo | URL) => {
      expect(String(input)).toContain('cursor=25');
      return new Response(JSON.stringify({ items: [], next_cursor: null, total: 25 }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    const page = await client.notifications(context, { cursor: 25, limit: 50 });
    expect(page).toMatchObject({ nextCursor: null, total: 25 });
  });

  it('envia filtros de severidade e tipo de evento', async () => {
    const client = new ApiClient('/api', async (input: RequestInfo | URL) => {
      expect(String(input)).toContain('severity=critical');
      expect(String(input)).toContain('event_type=case.updated');
      return new Response(JSON.stringify({ items: [], next_cursor: null, total: 0 }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    await client.notifications(context, { severity: 'critical', eventType: 'case.updated' });
  });

  it('envia correlação ao consultar auditoria', async () => {
    const client = new ApiClient('/api', async (input: RequestInfo | URL) => {
      expect(String(input)).toContain('correlation_id=req-1');
      return new Response(JSON.stringify({ items: [], next_cursor: null, coverage: 'complete' }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' as const };
    await client.auditPage(context, { correlationId: 'req-1' });
  });

  it('normaliza onboarding versionado e dossiê completo do produto', async () => {
    const client = new ApiClient('/api', async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('/onboarding/prepare-diagnostic')) {
        return new Response(JSON.stringify({
          session: { session_id: 'default', status: 'ready_to_start', revision: 3, missing_data: [], answers: {}, products: [], sources: [], contradictions: [] },
          questions: { status: 'complete', questions: [], missing_data: [] },
          persisted: true,
          available_products: [],
          prepared_diagnostic: { status: 'ready_to_start', command_id: 'cmd-1', missing_data: [], blocking_reasons: [], tasks_created: false },
        }), { status: 200 });
      }
      if (url.includes('/onboarding')) {
        return new Response(JSON.stringify({
          session: { session_id: 'default', status: 'waiting_data', revision: 1, missing_data: ['objective'], answers: {}, products: [], sources: [], contradictions: [] },
          questions: { status: 'questions_required', questions: [{ question_id: 'missing:objective', field: 'objective', purpose: 'fill_missing_data', question: 'Qual objetivo?' }], missing_data: ['objective'] },
          persisted: false,
          available_products: [{ id: 'p1', name: 'Produto 1', asin: 'B1', sku: 'S1', marketplace_id: 'br' }],
        }), { status: 200 });
      }
      return new Response(JSON.stringify({
        product: { id: 'p1', name: 'Produto 1', asin: 'B1', sku: 'S1', marketplace_id: 'br', version: 2, attributes: {}, observed: {} },
        plan: { state: 'available', owner: 'operator', next_action: 'Revisar dimensões', status: 'todo', missing_data: [] },
        cases: [{ case_id: 'c1', status: 'investigating', owner: 'operator', next_action: 'Revisar dimensões', evidence_refs: [] }],
        history: { state: 'available', events: [{ event_id: 'ev1', kind: 'audit:create', occurred_at: '2026-12-09T00:00:00Z', actor: 'op', status: 'allowed' }] },
        modules: { listing: { state: 'available', metrics: { proposals: 1 }, missing_data: [] }, ads: { state: 'disabled', explanation: 'module_frozen_until_phase_2_3', metrics: null, missing_data: ['module:ads'] } },
      }), { status: 200 });
    });
    const context = { id: 'op-1', accountId: 'a1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'operate' as const };
    const onb = await client.onboarding(context);
    expect(onb.questions.questions[0].field).toBe('objective');
    const prep = await client.prepareOnboardingDiagnostic(context, { commandId: 'cmd-1', expectedRevision: 2 });
    expect(prep.preparedDiagnostic?.status).toBe('ready_to_start');
    const dossier = await client.productDossier(context, 'p1');
    expect(dossier.plan?.nextAction).toBe('Revisar dimensões');
    expect(dossier.modules?.ads.state).toBe('disabled');
    expect(dossier.modules?.ads.metrics).toBeNull();
  });
});
