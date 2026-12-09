import type { AuditEvent } from './api';

const attentionResults = new Set(['failed', 'unknown', 'partial', 'blocked', 'error']);

/** Deriva avisos transitórios de eventos de auditoria, sem afirmar notificação persistida. */
export function attentionEvents(events: AuditEvent[]): AuditEvent[] {
  return events.filter((event) => attentionResults.has(event.result));
}
