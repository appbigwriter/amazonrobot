export function caseStatusLabel(status: string): string {
  const labels: Record<string, string> = { detected: 'Detectado', investigating: 'Em investigação', prepared: 'Preparado', awaiting_approval: 'Aguardando aprovação', executing: 'Em execução', verification: 'Em verificação', waiting_information: 'Aguardando informação', blocked: 'Bloqueado', execution_failed: 'Execução falhou', completed: 'Concluído', cancelled: 'Cancelado' };
  return labels[status] ?? 'Estado desconhecido';
}

export function caseStatusClass(status: string): 'status-pending' | 'status-stale' | 'status-error' | 'status-ready' | 'status-empty' {
  if (status === 'completed') return 'status-ready';
  if (status === 'blocked' || status === 'execution_failed') return 'status-error';
  if (status === 'waiting_information' || status === 'awaiting_approval' || status === 'verification') return 'status-stale';
  if (status === 'detected' || status === 'investigating' || status === 'prepared' || status === 'executing') return 'status-pending';
  return 'status-empty';
}

export function casePlanLabel(status: string, nextAction?: string): string {
  if (status === 'blocked') return nextAction ? `Bloqueado · próxima ação: ${nextAction}` : 'Bloqueado · próxima ação não informada';
  return nextAction ? `Próxima ação: ${nextAction}` : 'Próxima ação não informada';
}
