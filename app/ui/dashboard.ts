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
export function dashboardIntegrationIsStale(state: DataState): boolean {
  return state === 'partial' || state === 'stale';
}

export function dashboardCanRefresh(connected: boolean, state: DataState): boolean {
  return connected && state !== 'loading';
}

export function formatDashboardTimestamp(value: string | null): string | null {
  if (!value) return null;
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? 'horário não reconhecido' : parsed.toLocaleString('pt-BR');
}
