import type { DataState } from './domain';

/** Labels the shell using the query result, not merely the authentication state. */
export function dashboardShellStatus(connected: boolean, demoEnabled: boolean, state: DataState): string {
  if (!connected) return demoEnabled ? 'Demonstração local ativada' : 'Offline · conecte para consultar';
  const labels: Record<DataState, string> = {
    loading: 'Conectado · atualizando',
    ready: 'Conectado · dados consultados',
    empty: 'Conectado · nenhum dado retornado',
    partial: 'Conectado · dados parciais',
    stale: 'Conectado · snapshot antigo',
    error: 'Conectado · falha na consulta',
    forbidden: 'Conectado · acesso negado',
  };
  return labels[state];
}

/** Complementary cards are also old when the primary dashboard snapshot is old. */
export function dashboardIntegrationIsStale(integrationsFailed: boolean, dashboardForbidden: boolean, integrationForbidden = false): boolean {
  return integrationsFailed && !dashboardForbidden && !integrationForbidden;
}

export function dashboardIntegrationIsForbidden(integrationsFailed: boolean, integrationForbidden: boolean): boolean {
  return integrationsFailed && integrationForbidden;
}

export function dashboardCanRefresh(connected: boolean, state: DataState): boolean {
  return connected && state !== 'loading';
}

export function dashboardQueueEmpty(state: DataState, connected: boolean, demoEnabled: boolean, kind: 'cases' | 'tasks'): string {
  if (demoEnabled) return kind === 'cases' ? 'A demonstração não inclui casos persistidos.' : 'A demonstração não inclui tarefas persistidas.';
  if (state === 'forbidden') return 'Sem permissão para confirmar esta fila neste contexto.';
  if (state === 'error') return 'Não foi possível consultar esta fila agora.';
  if (state === 'stale') return 'A consulta falhou; a fila não pode ser confirmada agora.';
  if (state === 'partial') return 'Dados parciais; esta fila não pode ser confirmada agora.';
  if (!connected) return kind === 'cases' ? 'Conecte uma chave de acesso para listar casos.' : 'Conecte uma chave de acesso para listar tarefas e propostas.';
  return kind === 'cases' ? 'Nenhum caso persistido neste contexto.' : 'Nenhuma tarefa ou proposta persistida.';
}

export function dashboardIntegrationEmptyState(stale: boolean, hasSnapshot = true): 'empty' | 'stale' {
  return stale && hasSnapshot ? 'stale' : 'empty';
}

/** Keeps a refresh visibly distinct from an old snapshot or a confirmed response. */
export function dashboardIntegrationStatusKind(loading: boolean, stale: boolean): 'loading' | 'stale' | 'ready' {
  if (loading) return 'loading';
  return stale ? 'stale' : 'ready';
}

export function dashboardIntegrationStatusLabel(loading: boolean, stale: boolean): string {
  const kind = dashboardIntegrationStatusKind(loading, stale);
  if (kind === 'loading') return 'Atualizando…';
  if (kind === 'stale') return 'Última observação';
  return 'Estado retornado';
}

export function dashboardIntegrationStatusMessage(loading: boolean, stale: boolean): string | null {
  if (loading) return 'Consulta em andamento; os detalhes abaixo são a última observação conhecida.';
  if (stale) return 'A atualização desta conexão falhou; os detalhes abaixo são da última resposta conhecida.';
  return null;
}

/** Routes recovery to the product import screen without mutating from the dashboard. */
export function dashboardIntegrationAction(syncStatus: string, hasMore: boolean): 'Continuar importação' | 'Revisar importação' | null {
  if (hasMore) return 'Continuar importação';
  if (syncStatus === 'failed') return 'Revisar importação';
  return null;
}

export function dashboardIntegrationSyncMessage(syncStatus: string, hasMore: boolean): string | null {
  if (hasMore) return 'Cobertura parcial; há registros pendentes no checkpoint do servidor.';
  if (syncStatus === 'partial') return 'Cobertura parcial; confirme os registros antes de decidir.';
  if (syncStatus === 'failed') return 'A sincronização falhou; a coleção não pode ser considerada completa.';
  return null;
}

export function dashboardResponseState(hasContent: boolean, integrationsFailed: boolean): DataState {
  if (integrationsFailed) return 'partial';
  return hasContent ? 'ready' : 'empty';
}

export function dashboardSuccessNotice(): string {
  return 'Consulta concluída; dados e conexões foram retornados pelo servidor.';
}

export function dashboardQueueBadge(demoEnabled: boolean, stale: boolean): string {
  if (demoEnabled) return 'Exemplo local';
  return stale ? 'Última observação' : 'Persistido';
}

export function dashboardCaseVerificationLabel(status: string, verified: boolean): string {
  if (verified) return 'Verificação confirmada';
  if (status === 'verification') return 'Verificação pendente';
  return 'Resultado não confirmado';
}

export function dashboardMetricState(metricState: DataState, snapshotStale: boolean): DataState {
  return snapshotStale && metricState === 'ready' ? 'stale' : metricState;
}

export function dashboardMetricIsStale(metricState: DataState, snapshotStale: boolean): boolean {
  return snapshotStale && metricState === 'ready';
}

export function dashboardMetricAreaState(state: DataState): 'loading' | 'error' | 'forbidden' | 'partial' | 'stale' | 'empty' {
  if (state === 'loading' || state === 'error' || state === 'forbidden' || state === 'partial' || state === 'stale') return state;
  return 'empty';
}

export function dashboardQueueState(state: DataState): 'loading' | 'error' | 'forbidden' | 'partial' | 'stale' | 'empty' {
  return state === 'ready' ? 'empty' : state;
}

export function dashboardMetricEmptyMessage(state: DataState, connected: boolean, demoEnabled: boolean): string {
  if (demoEnabled) return 'A demonstração não inclui indicadores para este bloco.';
  if (state === 'loading') return 'Consultando indicadores do servidor…';
  if (state === 'error') return 'A consulta de indicadores falhou; tente novamente.';
  if (state === 'forbidden') return 'Este contexto não autoriza a leitura dos indicadores.';
  if (state === 'partial') return 'Indicadores parciais; algumas fontes ainda não foram confirmadas.';
  if (state === 'stale') return 'A consulta falhou; os indicadores não podem ser confirmados agora.';
  if (!connected) return 'Nenhum dado local está ativo.';
  return 'Não há indicadores disponíveis para este contexto.';
}

export function formatDashboardTimestamp(value: string | null): string | null {
  if (!value) return null;
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? 'horário não reconhecido' : parsed.toLocaleString('pt-BR');
}
