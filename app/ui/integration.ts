export function integrationSyncLabel(status: string): string {
  if (status === 'partial') return 'Sincronização parcial';
  if (status === 'completed') return 'Sincronização concluída';
  if (status === 'failed') return 'Sincronização falhou';
  if (status === 'not_started') return 'Sincronização não iniciada';
  return 'Estado de sincronização desconhecido';
}

export function integrationSyncClass(status: string): 'status-pending' | 'status-error' | 'status-stale' | 'status-empty' {
  if (status === 'completed') return 'status-pending';
  if (status === 'failed') return 'status-error';
  if (status === 'partial') return 'status-stale';
  return 'status-empty';
}

export function integrationConfigLabel(configured: boolean, mode: string): string {
  if (!configured) return 'Não configurada';
  return mode === 'read_only' ? 'Somente leitura' : 'Configurada';
}
