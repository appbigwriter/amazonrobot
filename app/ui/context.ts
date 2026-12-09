const permissionLabels: Record<string, string> = {
  read: 'Leitura',
  operate: 'Operação',
  approve: 'Revisão',
  admin: 'Administração',
};

export function contextPermissionLabel(permission: string): string {
  return permissionLabels[permission] ?? 'Permissão desconhecida';
}

export function contextNoticeRole(status: string): 'alert' | 'status' {
  return status === 'error' ? 'alert' : 'status';
}

export function contextNoticeLive(status: string): 'assertive' | 'polite' {
  return status === 'error' ? 'assertive' : 'polite';
}
