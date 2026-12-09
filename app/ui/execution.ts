import type { ApiExecution } from './api';

export function filterExecutions(items: ApiExecution[], status: string): ApiExecution[] {
  return status === 'all' ? items : items.filter((item) => item.status === status);
}

export function executionStatusClass(status: string | undefined, stale = false): 'status-ready' | 'status-pending' | 'status-stale' | 'status-error' | 'status-empty' {
  if (!status) return 'status-empty';
  if (stale || status === 'unknown' || status === 'partial') return 'status-stale';
  if (status === 'failed') return 'status-error';
  if (status === 'confirmed') return 'status-ready';
  return 'status-pending';
}

export function executionNeedsReadback(status: string): boolean {
  return ['sent_assisted', 'unknown', 'partial'].includes(status);
}
