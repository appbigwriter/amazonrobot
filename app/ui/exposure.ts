export function exposureStatusLabel(snapshotStatus: string, freshnessStatus: string): string {
  if (freshnessStatus === 'stale') return 'Desatualizada';
  if (freshnessStatus === 'current' && snapshotStatus === 'known') return 'Atual';
  if (snapshotStatus === 'exposure_unknown') return 'Exposição desconhecida';
  if (snapshotStatus === 'estimated') return 'Estimativa';
  return 'Estado desconhecido';
}

export function exposureStatusClass(snapshotStatus: string, freshnessStatus: string): 'status-pending' | 'status-stale' | 'status-empty' {
  if (freshnessStatus === 'stale' || snapshotStatus === 'exposure_unknown') return 'status-stale';
  if (freshnessStatus === 'current' && snapshotStatus === 'known') return 'status-pending';
  return 'status-empty';
}
