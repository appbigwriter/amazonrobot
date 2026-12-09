export function pauseStatusLabel(status: string): string {
  if (status === 'running') return 'Operação ativa';
  if (status === 'requested') return 'Pausa solicitada';
  if (status === 'paused') return 'Operação pausada';
  return 'Estado da pausa desconhecido';
}

export function pauseStatusClass(status: string): 'status-ready' | 'status-pending' | 'status-stale' | 'status-empty' {
  if (status === 'paused') return 'status-stale';
  if (status === 'requested') return 'status-pending';
  if (status === 'running') return 'status-ready';
  return 'status-empty';
}
