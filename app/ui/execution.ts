import type { ApiExecution } from './api';

export function filterExecutions(items: ApiExecution[], status: string): ApiExecution[] {
  return status === 'all' ? items : items.filter((item) => item.status === status);
}
