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

export function auditResultLabel(result: string): string {
  if (result === 'recorded') return 'Registrado';
  if (result === 'failed') return 'Falhou';
  if (result === 'partial') return 'Parcial';
  if (result === 'blocked') return 'Bloqueado';
  if (result === 'unknown') return 'Desconhecido';
  return 'Resultado desconhecido';
}

export function auditResultClass(result: string): 'status-ready' | 'status-error' | 'status-stale' | 'status-empty' {
  if (result === 'recorded') return 'status-ready';
  if (result === 'failed' || result === 'blocked') return 'status-error';
  if (result === 'partial' || result === 'unknown') return 'status-stale';
  return 'status-empty';
}

export function sortAuditEvents<T extends { occurredAt: string | null; id: string }>(items: T[]): T[] {
  return [...items].sort((left, right) => {
    const tLeft = left.occurredAt ? Date.parse(left.occurredAt) : 0;
    const tRight = right.occurredAt ? Date.parse(right.occurredAt) : 0;
    if (tRight !== tLeft) return tRight - tLeft;
    return left.id.localeCompare(right.id);
  });
}

export function dedupeAuditEvents<T extends { id: string }>(existing: T[], incoming: T[]): T[] {
  const seen = new Set(existing.map((item) => item.id));
  const merged = [...existing];
  for (const item of incoming) {
    if (!seen.has(item.id)) {
      seen.add(item.id);
      merged.push(item);
    }
  }
  return merged;
}
