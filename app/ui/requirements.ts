export function requirementsStatusLabel(status: string): string {
  if (status === 'requirements_available') return 'Requisitos disponíveis';
  if (status === 'forbidden') return 'Acesso não autorizado';
  if (status === 'unknown') return 'Requisitos desconhecidos';
  return 'Requisitos indisponíveis';
}

export function requirementsStatusClass(status: string): 'status-ready' | 'status-error' | 'status-stale' | 'status-empty' {
  if (status === 'requirements_available') return 'status-ready';
  if (status === 'forbidden') return 'status-error';
  if (status === 'unknown') return 'status-stale';
  return 'status-empty';
}
