export function readinessStatusLabel(status: string): string {
  if (status === 'pending') return 'Pendências';
  if (status === 'blocked') return 'Bloqueado';
  if (status === 'not_recommended') return 'Não recomendado';
  if (status === 'eligible_for_review') return 'Elegível para revisão';
  return 'Estado desconhecido';
}

export function readinessStatusClass(status: string): 'status-stale' | 'status-error' | 'status-pending' | 'status-empty' {
  if (status === 'pending' || status === 'blocked') return 'status-stale';
  if (status === 'not_recommended') return 'status-error';
  if (status === 'eligible_for_review') return 'status-pending';
  return 'status-empty';
}
