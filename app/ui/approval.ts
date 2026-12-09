export function approvalDecisionLabel(decision: string): string {
  if (decision === 'approved') return 'Aprovada';
  if (decision === 'revoked') return 'Revogada';
  if (decision === 'rejected') return 'Rejeitada';
  if (decision === 'changes_requested') return 'Ajustes solicitados';
  return 'Decisão desconhecida';
}

export function approvalDecisionClass(decision: string): 'status-ready' | 'status-stale' | 'status-error' | 'status-empty' {
  if (decision === 'approved') return 'status-ready';
  if (decision === 'revoked' || decision === 'changes_requested') return 'status-stale';
  if (decision === 'rejected') return 'status-error';
  return 'status-empty';
}
