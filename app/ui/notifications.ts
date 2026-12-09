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
