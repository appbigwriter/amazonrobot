import { describe, expect, it } from 'vitest';
import { acceptContextResponse, canAdvanceWorkflow, comparisonAllowed, decisionCanSubmit, decisionFailureState, focusLoopIndex, idempotencyKey, metricDisplay, nextTableQuery, shouldCreateIntent, uniqueRowIds } from '../../app/ui/domain';
import { contexts } from '../../app/ui/fixtures';
import { comparisonReportFilename, comparisonReportJson, compareReports, filterReportHistory, reportHistoryCsv, reportHistoryFilename } from '../../app/ui/report';
import { executionNeedsReadback, executionStatusClass, filterExecutions } from '../../app/ui/execution';
import { attentionEvents, groupNotifications, notificationDeliveryClass, notificationDeliveryIsError, notificationDeliveryLabel, notificationSeverityClass, notificationSeverityLabel } from '../../app/ui/notifications';
import { auditCoverageClass, auditCoverageLabel, auditResultClass, auditResultLabel } from '../../app/ui/audit';
import { exposureStatusClass, exposureStatusLabel } from '../../app/ui/exposure';
import { readinessStatusClass, readinessStatusLabel } from '../../app/ui/readiness';
import { integrationConfigLabel, integrationSyncClass, integrationSyncLabel } from '../../app/ui/integration';
import { requirementsStatusClass, requirementsStatusLabel } from '../../app/ui/requirements';
import { proposalStatusClass, proposalStatusLabel } from '../../app/ui/proposal';
import { reportComparisonStatusClass, reportComparisonStatusLabel } from '../../app/ui/report';
import { economicsStatusClass, economicsStatusLabel } from '../../app/ui/economics';
import { taskStatusClass, taskStatusLabel } from '../../app/ui/task';
import { approvalDecisionClass, approvalDecisionLabel } from '../../app/ui/approval';
import { casePlanLabel, caseStatusClass, caseStatusLabel } from '../../app/ui/case';
import { parseAppLocation, parseDeepLink, routeAriaCurrent } from '../../app/ui/navigation';
import { pauseStatusClass, pauseStatusLabel } from '../../app/ui/pause';
import { contextNoticeLive, contextNoticeRole, contextPermissionLabel } from '../../app/ui/context';
import { dashboardCanRefresh, dashboardCaseVerificationLabel, dashboardIntegrationAction, dashboardIntegrationEmptyState, dashboardIntegrationIsForbidden, dashboardIntegrationIsStale, dashboardIntegrationStatusKind, dashboardIntegrationStatusLabel, dashboardIntegrationStatusMessage, dashboardIntegrationSyncMessage, dashboardMetricAreaState, dashboardMetricEmptyMessage, dashboardMetricIsStale, dashboardMetricState, dashboardQueueBadge, dashboardQueueEmpty, dashboardQueueState, dashboardResponseState, dashboardShellStatus, dashboardSuccessNotice, formatDashboardTimestamp } from '../../app/ui/dashboard';

describe('contratos de UI', () => {
  it('não transforma valor ausente em zero', () => {
    expect(metricDisplay({ id: 'visits', label: 'Visitas', value: null, unit: 'visitas', state: 'empty', period: 'demo', updatedAt: null, source: null, definition: 'fixture' })).toBe('Indisponível');
  });

  it('anuncia somente a rota ativa para tecnologia assistiva', () => {
    expect(routeAriaCurrent('/relatorios', '/relatorios')).toBe('page');
    expect(routeAriaCurrent('/relatorios', '/notificacoes')).toBeUndefined();
  });

  it('preserva seleção profunda ao compor navegação do dashboard', () => {
    expect(parseAppLocation('/equipe?task_id=t-1')).toEqual({ path: '/equipe', search: '?task_id=t-1' });
    expect(parseAppLocation('/aprovacoes?proposal_id=p-1&revision=2')).toEqual({ path: '/aprovacoes', search: '?proposal_id=p-1&revision=2' });
    expect(parseDeepLink('/produtos/prod-42')).toEqual({ basePath: '/produtos', itemId: 'prod-42' });
    expect(parseDeepLink('/diagnosticos/case-7')).toEqual({ basePath: '/diagnosticos', itemId: 'case-7' });
  });

  it('não chama snapshot vazio ou antigo de dados atualizados', () => {
    expect(dashboardShellStatus(true, false, 'empty')).toBe('Conectado · nenhum dado retornado');
    expect(dashboardShellStatus(true, false, 'stale')).toBe('Conectado · snapshot antigo');
    expect(dashboardIntegrationIsStale(true, false)).toBe(true);
    expect(dashboardIntegrationIsStale(false, false)).toBe(false);
    expect(dashboardIntegrationIsStale(true, true)).toBe(false);
    expect(dashboardIntegrationIsStale(true, false, true)).toBe(false);
    expect(dashboardIntegrationIsForbidden(true, true)).toBe(true);
    expect(dashboardIntegrationIsForbidden(false, true)).toBe(false);
    expect(dashboardCanRefresh(true, 'ready')).toBe(true);
    expect(dashboardCanRefresh(true, 'loading')).toBe(false);
    expect(dashboardCanRefresh(false, 'ready')).toBe(false);
    expect(dashboardQueueEmpty('stale', true, false, 'cases')).toContain('não pode ser confirmada');
    expect(dashboardQueueEmpty('forbidden', true, false, 'tasks')).toContain('Sem permissão');
    expect(dashboardQueueEmpty('partial', true, false, 'cases')).toContain('Dados parciais');
    expect(dashboardIntegrationEmptyState(true)).toBe('stale');
    expect(dashboardIntegrationEmptyState(false)).toBe('empty');
    expect(dashboardIntegrationEmptyState(true, false)).toBe('empty');
    expect(dashboardIntegrationStatusKind(true, true)).toBe('loading');
    expect(dashboardIntegrationStatusKind(false, true)).toBe('stale');
    expect(dashboardIntegrationStatusKind(false, false)).toBe('ready');
    expect(dashboardIntegrationStatusLabel(true, true)).toBe('Atualizando…');
    expect(dashboardIntegrationStatusLabel(false, true)).toBe('Última observação');
    expect(dashboardIntegrationStatusMessage(true, true)).toContain('em andamento');
    expect(dashboardIntegrationStatusMessage(false, true)).toContain('falhou');
    expect(dashboardIntegrationStatusMessage(false, false)).toBeNull();
    expect(dashboardIntegrationAction('partial', true)).toBe('Continuar importação');
    expect(dashboardIntegrationAction('failed', false)).toBe('Revisar importação');
    expect(dashboardIntegrationAction('completed', false)).toBeNull();
    expect(dashboardIntegrationSyncMessage('partial', true)).toContain('pendentes');
    expect(dashboardIntegrationSyncMessage('partial', false)).toContain('Cobertura parcial');
    expect(dashboardIntegrationSyncMessage('failed', false)).toContain('não pode ser considerada completa');
    expect(dashboardIntegrationSyncMessage('completed', false)).toBeNull();
    expect(dashboardResponseState(false, true)).toBe('partial');
    expect(dashboardResponseState(false, false)).toBe('empty');
    expect(dashboardResponseState(true, false)).toBe('ready');
    expect(dashboardSuccessNotice()).toContain('Consulta concluída');
    expect(dashboardQueueBadge(false, true)).toBe('Última observação');
    expect(dashboardQueueBadge(false, false)).toBe('Persistido');
    expect(dashboardQueueBadge(true, true)).toBe('Exemplo local');
    expect(dashboardMetricState('ready', true)).toBe('stale');
    expect(dashboardMetricState('error', false)).toBe('error');
    expect(dashboardMetricState('error', true)).toBe('error');
    expect(dashboardMetricState('forbidden', true)).toBe('forbidden');
    expect(dashboardMetricIsStale('ready', true)).toBe(true);
    expect(dashboardMetricIsStale('error', true)).toBe(false);
    expect(dashboardMetricIsStale('partial', true)).toBe(false);
    expect(dashboardCaseVerificationLabel('verification', false)).toBe('Verificação pendente');
    expect(dashboardCaseVerificationLabel('completed', true)).toBe('Verificação confirmada');
    expect(dashboardCaseVerificationLabel('completed', false)).toBe('Resultado não confirmado');
    expect(dashboardMetricAreaState('loading')).toBe('loading');
    expect(dashboardMetricAreaState('ready')).toBe('empty');
    expect(dashboardMetricAreaState('stale')).toBe('stale');
    expect(dashboardMetricAreaState('partial')).toBe('partial');
    expect(dashboardQueueState('error')).toBe('error');
    expect(dashboardQueueState('ready')).toBe('empty');
    expect(dashboardQueueEmpty('error', true, false, 'cases')).toContain('Não foi possível');
    expect(dashboardMetricEmptyMessage('error', true, false)).toContain('falhou');
    expect(dashboardMetricEmptyMessage('forbidden', true, false)).toContain('não autoriza');
    expect(dashboardMetricEmptyMessage('stale', true, false)).toContain('não podem ser confirmados');
  });

  it('não apresenta data inválida como horário factual', () => {
    expect(formatDashboardTimestamp('not-a-date')).toBe('horário não reconhecido');
    expect(formatDashboardTimestamp(null)).toBeNull();
  });

  it('invalida página e seleção quando filtro muda', () => {
    const query = nextTableQuery({ search: '', sortBy: 'name', direction: 'asc', page: 3, pageSize: 10, selectedIds: ['x'], queryVersion: 4 }, { search: 'sku' });
    expect(query.page).toBe(1);
    expect(query.selectedIds).toEqual([]);
    expect(query.queryVersion).toBe(5);
  });

  it('descarta resposta de contexto antiga e identifica IDs duplicados', () => {
    const state = { active: contexts[0], requested: contexts[1], requestId: 2, status: 'pending' as const };
    expect(acceptContextResponse(state, 1, contexts[0])).toEqual(state);
    expect(uniqueRowIds([{ id: 'a' }, { id: 'a' }])).toEqual({ valid: false, duplicateId: 'a' });
  });

  it('não trata opções disponíveis como contexto ativo antes da confirmação', () => {
    const state = { active: null, requested: null, requestId: 0, status: 'idle' as const };
    expect(state.active).toBeNull();
    expect(acceptContextResponse(state, 0, null)).toEqual(state);
  });

  it('bloqueia comparação de métricas incompatíveis', () => {
    expect(comparisonAllowed({ period: 'P1', definition: 'D', source: 'S' }, { period: 'P2', definition: 'D', source: 'S' }).allowed).toBe(false);
  });

  it('não cria duas intenções com a mesma chave', () => {
    const keys = new Set<string>();
    const key = idempotencyKey('acct-demo:br', 'pergunta', 1);
    expect(shouldCreateIntent(keys, key)).toBe(true);
    expect(shouldCreateIntent(keys, key)).toBe(false);
  });

  it('mantém estados inconclusivos de execução como stale e exige readback', () => {
    expect(executionStatusClass('unknown')).toBe('status-stale');
    expect(executionStatusClass('partial')).toBe('status-stale');
    expect(executionStatusClass('sent_assisted')).toBe('status-pending');
    expect(executionStatusClass('sent_assisted', true)).toBe('status-stale');
    expect(executionStatusClass('failed')).toBe('status-error');
    expect(executionStatusClass('confirmed')).toBe('status-ready');
    expect(executionNeedsReadback('sent_assisted')).toBe(true);
    expect(executionNeedsReadback('prepared')).toBe(false);
  });

  it('cicla foco do modal sem escapar para a página', () => {
    expect(focusLoopIndex(3, 2, true)).toBe(0);
    expect(focusLoopIndex(3, 0, false)).toBe(2);
    expect(focusLoopIndex(0, 0, true)).toBe(-1);
  });

  it('agrupa avisos pelo group_key sem esconder itens individuais', () => {
    const item = (id: string, groupKey: string | null): import('../../app/ui/api').NotificationItem => ({ id, groupKey, eventId: `event-${id}`, eventType: 'notice', severity: 'notice', title: id, objectRef: `object:${id}`, occurredAt: null, read: false, readAt: null, deliveryStatus: 'internal', deliveryAttempts: 0, evidenceRefs: [], version: 1 });
    const groups = groupNotifications([item('n1', 'case-1'), item('n2', 'case-1'), item('n3', null)]);
    expect(groups.map((group) => [group.key, group.items.map((entry) => entry.id)])).toEqual([['case-1', ['n1', 'n2']], ['n3', ['n3']]]);
  });

  it('expõe estado de entrega sem presumir canal externo', () => {
    expect(notificationDeliveryLabel('pending')).toBe('Pendente');
    expect(notificationDeliveryClass('pending')).toBe('status-pending');
    expect(notificationDeliveryClass('failed')).toBe('status-error');
    expect(notificationDeliveryLabel('unexpected')).toBe('unexpected');
    expect(notificationDeliveryLabel('suppressed')).toBe('Suprimida');
    expect(notificationDeliveryClass('suppressed')).toBe('status-stale');
    expect(notificationDeliveryIsError('failed')).toBe(true);
    expect(notificationDeliveryIsError('expired')).toBe(true);
    expect(notificationDeliveryIsError('unknown')).toBe(false);
  });

  it('normaliza severidade desconhecida sem expor valor cru', () => {
    expect(notificationSeverityLabel('unexpected')).toBe('Severidade desconhecida');
    expect(notificationSeverityClass('unexpected', false)).toBe('status-stale');
    expect(notificationSeverityClass('critical', true)).toBe('status-error');
  });

  it('não declara auditoria completa quando a cobertura é desconhecida', () => {
    expect(auditCoverageLabel('unknown')).toBe('Cobertura desconhecida');
    expect(auditCoverageClass('unknown')).toBe('status-empty');
    expect(auditCoverageLabel('partial')).toBe('Cobertura parcial');
    expect(auditCoverageClass('partial')).toBe('status-stale');
  });

  it('mantém resultado de auditoria desconhecido fora de sucesso', () => {
    expect(auditResultLabel('unknown')).toBe('Desconhecido');
    expect(auditResultClass('unknown')).toBe('status-stale');
    expect(auditResultLabel('recorded')).toBe('Registrado');
    expect(auditResultClass('recorded')).toBe('status-ready');
  });

  it('expõe estado de exposição e freshness sem fingir disponibilidade', () => {
    expect(exposureStatusLabel('unknown', 'unknown')).toBe('Estado desconhecido');
    expect(exposureStatusClass('unknown', 'unknown')).toBe('status-empty');
    expect(exposureStatusLabel('estimated', 'current')).toBe('Estimativa');
    expect(exposureStatusLabel('known', 'stale')).toBe('Desatualizada');
    expect(exposureStatusClass('known', 'stale')).toBe('status-stale');
  });

  it('normaliza readiness bloqueado e desconhecido', () => {
    expect(readinessStatusLabel('blocked')).toBe('Bloqueado');
    expect(readinessStatusClass('blocked')).toBe('status-stale');
    expect(readinessStatusLabel('unexpected')).toBe('Estado desconhecido');
    expect(readinessStatusClass('unexpected')).toBe('status-empty');
  });

  it('mantém integração desconhecida como estado factual', () => {
    expect(integrationSyncLabel('unknown')).toBe('Estado de sincronização desconhecido');
    expect(integrationSyncClass('unknown')).toBe('status-empty');
    expect(integrationConfigLabel(true, 'read_only')).toBe('Somente leitura');
    expect(integrationConfigLabel(false, 'read_only')).toBe('Não configurada');
  });

  it('mantém requisitos desconhecidos fora de um estado elegível', () => {
    expect(requirementsStatusLabel('unknown')).toBe('Requisitos desconhecidos');
    expect(requirementsStatusClass('unknown')).toBe('status-stale');
    expect(requirementsStatusLabel('forbidden')).toBe('Acesso não autorizado');
    expect(requirementsStatusClass('forbidden')).toBe('status-error');
  });

  it('mantém a barreira de pausa desconhecida fora de um estado ativo', () => {
    expect(pauseStatusLabel('unexpected')).toBe('Estado da pausa desconhecido');
    expect(pauseStatusClass('unexpected')).toBe('status-empty');
    expect(pauseStatusClass('paused')).toBe('status-stale');
  });

  it('não expõe permissões desconhecidas como se fossem válidas', () => {
    expect(contextPermissionLabel('read')).toBe('Leitura');
    expect(contextPermissionLabel('unexpected')).toBe('Permissão desconhecida');
  });

  it('anuncia recusa de contexto assertivamente e validação sem interromper', () => {
    expect(contextNoticeRole('error')).toBe('alert');
    expect(contextNoticeLive('error')).toBe('assertive');
    expect(contextNoticeRole('pending')).toBe('status');
    expect(contextNoticeLive('pending')).toBe('polite');
  });

  it('normaliza estado da proposta sem exibir código cru', () => {
    expect(proposalStatusLabel('changes_requested')).toBe('Ajustes solicitados');
    expect(proposalStatusClass('changes_requested')).toBe('status-stale');
    expect(proposalStatusLabel('unexpected')).toBe('Estado desconhecido');
    expect(proposalStatusClass('approved')).toBe('status-ready');
  });

  it('mantém comparação de relatório inconclusiva e desconhecida explícitas', () => {
    expect(reportComparisonStatusLabel('inconclusive')).toBe('Inconclusivo');
    expect(reportComparisonStatusClass('inconclusive')).toBe('status-stale');
    expect(reportComparisonStatusLabel('unexpected')).toBe('Resultado desconhecido');
    expect(reportComparisonStatusClass('unexpected')).toBe('status-empty');
  });

  it('mantém estimativa econômica desconhecida sem presumir margem', () => {
    expect(economicsStatusLabel('unknown')).toBe('Estado desconhecido');
    expect(economicsStatusClass('unknown')).toBe('status-empty');
    expect(economicsStatusLabel('estimated')).toBe('Estimativa');
    expect(economicsStatusClass('estimated')).toBe('status-pending');
  });

  it('normaliza estados de tarefa desconhecidos e bloqueados', () => {
    expect(taskStatusLabel('blocked')).toBe('Bloqueada');
    expect(taskStatusClass('blocked')).toBe('status-error');
    expect(taskStatusLabel('unexpected')).toBe('Estado desconhecido');
    expect(taskStatusClass('unexpected')).toBe('status-empty');
  });

  it('normaliza decisão desconhecida sem presumir aprovação', () => {
    expect(approvalDecisionLabel('unexpected')).toBe('Decisão desconhecida');
    expect(approvalDecisionClass('unexpected')).toBe('status-empty');
    expect(approvalDecisionClass('approved')).toBe('status-ready');
  });

  it('normaliza ciclo de caso desconhecido e concluído', () => {
    expect(caseStatusLabel('unexpected')).toBe('Estado desconhecido');
    expect(caseStatusClass('unexpected')).toBe('status-empty');
    expect(caseStatusLabel('completed')).toBe('Concluído');
    expect(casePlanLabel('blocked')).toBe('Bloqueado · próxima ação não informada');
    expect(casePlanLabel('blocked', 'Reunir evidência')).toContain('Reunir evidência');
    expect(casePlanLabel('investigating')).toBe('Próxima ação não informada');
    expect(caseStatusClass('completed')).toBe('status-ready');
  });

  it('nomeia exportação de relatório pelo escopo autorizado', () => {
    expect(reportHistoryFilename({ id: 'op', accountId: 'account/1', accountName: 'Conta', marketplaceId: 'br-1', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' })).toBe('historico-relatorios-account_1-br-1.csv');
  });

  it('exige evidência para concluir workflow', () => {
    expect(canAdvanceWorkflow('verifying', 'completed', false).allowed).toBe(false);
    expect(canAdvanceWorkflow('verifying', 'completed', true).allowed).toBe(true);
  });

  it('mantém decisão desconhecida após falha repetível e bloqueia duplicata', () => {
    expect(decisionFailureState(true)).toBe('unknown');
    expect(decisionFailureState(false)).toBe('error');
    expect(decisionCanSubmit(true, 'draft', 'idle')).toBe(true);
    expect(decisionCanSubmit(true, 'draft', 'loading')).toBe(false);
    expect(decisionCanSubmit(true, 'draft', 'unknown')).toBe(false);
  });

  it('compara histórico e exporta apenas metadados autorizados', () => {
    const left = { evidenceId: 'ev-1', name: 'a.csv', checksum: 'a', period: 'P1', rowsCount: 2, coverage: 'complete', warnings: ['origem'], collectedAt: '2026-12-01' };
    const right = { evidenceId: 'ev-2', name: 'b.csv', checksum: 'b', period: 'P2', rowsCount: 4, coverage: 'partial', warnings: ['origem', 'lacuna'], collectedAt: '2026-12-02' };
    expect(compareReports(left, right)).toMatchObject({ rowDelta: 2, coverageChanged: true, periodChanged: true, checksumChanged: true, warningsAdded: ['lacuna'] });
    const csv = reportHistoryCsv([left, right]);
    expect(csv).toContain('evidence_id,name,checksum');
    expect(csv).toContain('ev-1,a.csv,a,P1,2,complete,origem,2026-12-01');
  });

  it('filtra histórico de relatórios por cobertura e metadados', () => {
    const items = [
      { evidenceId: 'ev-1', name: 'completo.csv', checksum: 'abc', period: '2026-12', rowsCount: 2, coverage: 'complete', warnings: [], collectedAt: null },
      { evidenceId: 'ev-2', name: 'parcial.csv', checksum: 'def', period: '2026-11', rowsCount: 1, coverage: 'partial', warnings: ['currency_missing'], collectedAt: null },
      { evidenceId: 'ev-3', name: 'desconhecido.csv', checksum: null, period: null, rowsCount: 0, coverage: 'server_unknown', warnings: [], collectedAt: null },
    ];
    expect(filterReportHistory(items, { coverage: 'partial' }).map((item) => item.evidenceId)).toEqual(['ev-2']);
    expect(filterReportHistory(items, { coverage: 'unknown', query: 'EV-3' }).map((item) => item.evidenceId)).toEqual(['ev-3']);
    expect(filterReportHistory(items, { query: 'currency_missing' }).map((item) => item.evidenceId)).toEqual(['ev-2']);
  });

  it('exporta comparação server-authoritative com escopo e limitações', () => {
    const result = { status: 'inconclusive', reportId: 'ev/1', context: { account_id: 'a1' }, period: { from: '2026-12-01', to: '2026-12-02' }, metricRef: 'orders', quality: {}, comparison: { classification: 'inconclusive' }, evidenceRefs: ['ev-1'], coverage: 'partial', limitations: ['currency_missing'], causalClaim: false, externalMutation: 'not_executed' };
    expect(comparisonReportJson(result)).toContain('currency_missing');
    expect(comparisonReportJson(result)).toContain('external_mutation');
    expect(comparisonReportFilename({ id: 'op', accountId: 'a/1', accountName: 'Conta', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'UTC', permission: 'read' }, 'ev/1')).toBe('comparacao-relatorio-a_1-br-ev_1.json');
  });

  it('filtra histórico de execução sem perder estados desconhecidos', () => {
    const items = [
      { id: 'e1', proposalId: 'p1', revision: 1, payload: {}, payloadHash: 'a', status: 'prepared', mode: 'assisted', idempotencyKey: null, sentAt: null, confirmedAt: null, externalReference: null, verification: {}, version: 1, createdAt: null, updatedAt: null },
      { id: 'e2', proposalId: 'p1', revision: 1, payload: {}, payloadHash: 'b', status: 'unknown', mode: 'assisted', idempotencyKey: null, sentAt: null, confirmedAt: null, externalReference: null, verification: {}, version: 2, createdAt: null, updatedAt: null },
    ];
    expect(filterExecutions(items, 'unknown').map((item) => item.id)).toEqual(['e2']);
    expect(filterExecutions(items, 'all')).toHaveLength(2);
  });

  it('deriva avisos somente de resultados de atenção da auditoria', () => {
    const base = { actorId: null, actorType: 'system', action: 'x', objectType: 'execution', objectId: 'e1', correlationId: null, metadata: {}, occurredAt: null, references: [] };
    expect(attentionEvents([{ ...base, id: 'a', result: 'unknown' }, { ...base, id: 'b', result: 'recorded' }, { ...base, id: 'c', result: 'failed' }]).map((item) => item.id)).toEqual(['a', 'c']);
  });
});
