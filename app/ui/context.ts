const permissionLabels: Record<string, string> = {
  read: 'Leitura',
  operate: 'Operação',
  approve: 'Revisão',
  admin: 'Administração',
};

export function contextPermissionLabel(permission: string): string {
  return permissionLabels[permission] ?? 'Permissão desconhecida';
}
