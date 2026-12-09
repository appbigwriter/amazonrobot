export function economicsStatusLabel(status: string): string {
  if (status === 'estimated') return 'Estimativa';
  if (status === 'empty') return 'Sem estimativa';
  if (status === 'unknown') return 'Estado desconhecido';
  return status ? status : 'Não consultada';
}

export function economicsStatusClass(status: string): 'status-pending' | 'status-stale' | 'status-empty' {
  if (status === 'estimated') return 'status-pending';
  if (status === 'empty' || status === 'unknown') return 'status-empty';
  return 'status-stale';
}
