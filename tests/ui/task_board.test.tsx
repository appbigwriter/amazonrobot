import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { describe, expect, it } from 'vitest';
import type { ApiClient, ApiTask } from '../../app/ui/api';
import { TaskBoard } from '../../app/web/src/TaskBoard';
import type { OperationContext } from '../../app/ui/domain';

const context: OperationContext = {
  id: 'op-ui', accountId: 'acct-ui', accountName: 'Conta UI',
  marketplaceId: 'mkt-ui', marketplaceName: 'Marketplace UI', currency: 'USD', timezone: 'UTC', permission: 'admin',
};
const tasks: ApiTask[] = [
  { id: 'task-source', caseId: 'case-ui', title: 'Coletar evidência', assignee: 'catalog', criterion: 'Fonte conferida', status: 'completed', priority: 1, dependsOn: [], version: 1 },
  { id: 'task-dependent', caseId: 'case-ui', title: 'Revisar listing', assignee: 'reviewer', criterion: 'Revisão concluída', status: 'todo', priority: 2, dependsOn: ['task-source'], version: 1 },
];

describe('quadro de tarefas', () => {
  it('renderiza dependências persistidas e identificador copiável', async () => {
    (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    const host = document.createElement('div');
    document.body.appendChild(host);
    const root = createRoot(host);
    await act(async () => root.render(<TaskBoard active={context} tasks={tasks} cases={[{ id: 'case-ui', title: 'Caso UI', status: 'investigating' }]} evidence={[]} api={{} as ApiClient} connected onReload={() => undefined} />));
    expect(host.querySelector('[data-task-id="task-dependent"]')).not.toBeNull();
    expect(host.textContent).toContain('ID: task-dependent');
    expect(host.textContent).toContain('Dependências: 1');
    expect(host.querySelector('[data-task-id="task-dependent"] details')?.textContent).toContain('task-source');
    root.unmount();
    host.remove();
  });
});
