export function auditCoverageLabel(coverage: string): string {
  if (coverage === 'complete') return 'Cobertura completa';
  if (coverage === 'partial') return 'Cobertura parcial';
  return 'Cobertura desconhecida';
}

export function auditCoverageClass(coverage: string): 'status-pending' | 'status-stale' | 'status-empty' {
  if (coverage === 'complete') return 'status-pending';
  if (coverage === 'partial') return 'status-stale';
  return 'status-empty';
}
