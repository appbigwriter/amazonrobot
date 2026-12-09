export function proposalStatusLabel(status: string): string {
  if (status === 'draft') return 'Rascunho';
  if (status === 'pending') return 'Pendente';
  if (status === 'approved') return 'Aprovada';
  if (status === 'rejected') return 'Rejeitada';
  if (status === 'changes_requested') return 'Ajustes solicitados';
  if (status === 'expired') return 'Expirada';
  if (status === 'superseded') return 'Substituída';
  return 'Estado desconhecido';
}

export function proposalStatusClass(status: string): 'status-pending' | 'status-ready' | 'status-error' | 'status-stale' | 'status-empty' {
  if (status === 'draft' || status === 'pending') return 'status-pending';
  if (status === 'approved') return 'status-ready';
  if (status === 'rejected') return 'status-error';
  if (status === 'changes_requested' || status === 'expired' || status === 'superseded') return 'status-stale';
  return 'status-empty';
}
