export function taskStatusLabel(status: string): string {
  const labels: Record<string, string> = { todo: 'Pendente', pending: 'Pendente', in_progress: 'Em andamento', blocked: 'Bloqueada', waiting_information: 'Aguardando informação', completed: 'Concluída' };
  return labels[status] ?? 'Estado desconhecido';
}

export function taskStatusClass(status: string): 'status-pending' | 'status-stale' | 'status-error' | 'status-ready' | 'status-empty' {
  if (status === 'completed') return 'status-ready';
  if (status === 'blocked') return 'status-error';
  if (status === 'waiting_information') return 'status-stale';
  if (status === 'todo' || status === 'pending' || status === 'in_progress') return 'status-pending';
  return 'status-empty';
}
