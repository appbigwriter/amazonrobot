import type { AuditEvent, NotificationItem } from './api';

const attentionResults = new Set(['failed', 'unknown', 'partial', 'blocked', 'error']);

/** Deriva avisos transitórios de eventos de auditoria, sem afirmar notificação persistida. */
export function attentionEvents(events: AuditEvent[]): AuditEvent[] {
  return events.filter((event) => attentionResults.has(event.result));
}

export interface NotificationGroup {
  key: string;
  items: NotificationItem[];
}

export function groupNotifications(items: NotificationItem[]): NotificationGroup[] {
  const groups: NotificationGroup[] = [];
  const byKey = new Map<string, NotificationGroup>();
  for (const item of items) {
    const key = item.groupKey?.trim() || item.id;
    let group = byKey.get(key);
    if (!group) {
      group = { key, items: [] };
      byKey.set(key, group);
      groups.push(group);
    }
    group.items.push(item);
  }
  return groups;
}

export function notificationDeliveryLabel(status: string): string {
  const labels: Record<string, string> = { internal: 'Interna', pending: 'Pendente', delivered: 'Entregue', failed: 'Falhou', blocked: 'Bloqueada', suppressed: 'Suprimida', expired: 'Expirada', unknown: 'Desconhecida' };
  return labels[status] ?? (status || 'Desconhecida');
}

export function notificationDeliveryClass(status: string): 'status-ready' | 'status-pending' | 'status-stale' | 'status-error' | 'status-empty' {
  if (status === 'delivered') return 'status-ready';
  if (status === 'failed' || status === 'blocked' || status === 'expired') return 'status-error';
  if (status === 'pending' || status === 'internal') return 'status-pending';
  if (status === 'unknown' || status === 'suppressed') return 'status-stale';
  return 'status-empty';
}

export function notificationDeliveryIsError(status: string): boolean {
  return status === 'failed' || status === 'blocked' || status === 'expired' || status === 'error';
}

export function notificationSeverityLabel(severity: string): string {
  const labels: Record<string, string> = { info: 'Informativo', notice: 'Aviso', warning: 'Atenção', critical: 'Crítico' };
  return labels[severity] ?? 'Severidade desconhecida';
}

export function notificationSeverityClass(severity: string, read: boolean): 'status-error' | 'status-stale' | 'status-empty' {
  if (severity === 'critical') return 'status-error';
  if (!read) return 'status-stale';
  return 'status-empty';
}
