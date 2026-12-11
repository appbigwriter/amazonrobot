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

export function safeAuditTimeZone(timeZone?: string | null): string {
  const candidate = (timeZone ?? '').trim();
  if (!candidate) return 'UTC';
  try {
    new Intl.DateTimeFormat('en-CA', { timeZone: candidate }).format(new Date(0));
    return candidate;
  } catch {
    return 'UTC';
  }
}

export function auditDayKey(value: string | null, timeZone?: string | null): string {
  if (!value) return 'unknown';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'unknown';
  const tz = safeAuditTimeZone(timeZone);
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: tz,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(date);
  const year = parts.find((part) => part.type === 'year')?.value;
  const month = parts.find((part) => part.type === 'month')?.value;
  const day = parts.find((part) => part.type === 'day')?.value;
  return year && month && day ? `${year}-${month}-${day}` : 'unknown';
}

export function auditDayLabel(value: string | null, timeZone?: string | null): string {
  if (!value) return 'Data não informada';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Data não informada';
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'full',
    timeZone: safeAuditTimeZone(timeZone),
  }).format(date);
}

export function sortAuditEvents<T extends { occurredAt: string | null; id: string }>(items: T[]): T[] {
  return [...items].sort((left, right) => {
    const parsedLeft = left.occurredAt ? Date.parse(left.occurredAt) : 0;
    const parsedRight = right.occurredAt ? Date.parse(right.occurredAt) : 0;
    const tLeft = Number.isFinite(parsedLeft) ? parsedLeft : 0;
    const tRight = Number.isFinite(parsedRight) ? parsedRight : 0;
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

export function groupAuditEventsByDay<T extends { occurredAt: string | null; id: string }>(
  items: T[],
  timeZone?: string | null,
): Array<{ day: string; label: string; items: T[] }> {
  const sorted = sortAuditEvents(items);
  const groups = new Map<string, T[]>();
  for (const item of sorted) {
    const key = auditDayKey(item.occurredAt, timeZone);
    const group = groups.get(key) ?? [];
    group.push(item);
    groups.set(key, group);
  }
  return Array.from(groups.entries()).map(([day, groupItems]) => ({
    day,
    label: auditDayLabel(groupItems[0]?.occurredAt ?? null, timeZone),
    items: groupItems,
  }));
}
