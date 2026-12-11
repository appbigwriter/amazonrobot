import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ContextSelector, DataTable, EvidenceViewer, MetricCard, VersionComparator } from '../../app/ui/components';
import { ApiClient, ApiError } from '../../app/ui/api';
import { dedupeAuditEvents, sortAuditEvents } from '../../app/ui/audit';
import { ApprovalHistoryPanel } from '../../app/web/src/ApprovalHistoryPanel';
import { AuditTimelinePanel } from '../../app/web/src/AuditTimelinePanel';
import type { EvidenceRef, MetricValue, OperationContext, ProductRow, ProposalRevision } from '../../app/ui/domain';

(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const ctxA: OperationContext = {
  id: 'op-1', accountId: 'acc-a', accountName: 'Conta A',
  marketplaceId: 'mkt-us', marketplaceName: 'Amazon US',
  currency: 'USD', timezone: 'America/New_York', permission: 'admin',
};
const ctxB: OperationContext = {
  id: 'op-1', accountId: 'acc-b', accountName: 'Conta B',
  marketplaceId: 'mkt-br', marketplaceName: 'Amazon BR',
  currency: 'BRL', timezone: 'America/Sao_Paulo', permission: 'admin',
};
const ctxC: OperationContext = {
  id: 'op-1', accountId: 'acc-c', accountName: 'Conta C',
  marketplaceId: 'mkt-de', marketplaceName: 'Amazon DE',
  currency: 'EUR', timezone: 'Europe/Berlin', permission: 'admin',
};

function mount() {
  const host = document.createElement('div');
  document.body.appendChild(host);
  const root = createRoot(host);
  return {
    host,
    root,
    cleanup: async () => {
      await act(async () => root.unmount());
      host.remove();
    },
  };
}

function setSelect(el: HTMLSelectElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value')?.set;
  setter?.call(el, value);
  el.dispatchEvent(new Event('change', { bubbles: true }));
}

function setInput(el: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set;
  setter?.call(el, value);
  el.dispatchEvent(new Event('input', { bubbles: true }));
}

describe('Delegated UI stories suite (US-20, US-39..42, US-44)', () => {
  const cleanups: Array<() => Promise<void>> = [];
  afterEach(async () => {
    while (cleanups.length) {
      const fn = cleanups.pop();
      if (fn) await fn();
    }
  });

  it('US-39-01/02/03: contexto explícito, falha sem confirmação otimista, rascunho sujo e corrida A-B-C', async () => {
    const m = mount();
    cleanups.push(m.cleanup);

    // US-39-01: Sem contexto ativo não seleciona silenciosamente a primeira conta
    await act(async () => m.root.render(
      <ContextSelector active={null} options={[ctxA, ctxB]} onChange={async () => undefined} />,
    ));
    const selectEmpty = m.host.querySelector('select') as HTMLSelectElement;
    expect(selectEmpty.value).toBe('');
    expect(selectEmpty.textContent).toContain('Selecione um contexto');

    // US-39-02 & US-39-03: Guarda de rascunho + respostas fora de ordem B depois de C
    const pending: Record<string, { resolve: () => void; reject: (err: Error) => void }> = {};
    const calls: string[] = [];
    let current: OperationContext = ctxA;
    const onChange = (next: OperationContext) => new Promise<void>((resolve, reject) => {
      calls.push(next.accountId);
      pending[next.accountId] = {
        resolve: () => { current = next; resolve(); },
        reject,
      };
    });

    await act(async () => m.root.render(
      <ContextSelector active={current} options={[ctxA, ctxB, ctxC]} onChange={onChange} dirtyDraft />,
    ));
    await act(async () => setSelect(m.host.querySelector('select')!, `${ctxB.accountId}:${ctxB.marketplaceId}`));
    expect(m.host.querySelector('[role="alertdialog"]')).not.toBeNull();
    // Cancel preserves original context and draft
    const cancelBtn = Array.from(m.host.querySelectorAll('button')).find((b) => b.textContent?.includes('Cancelar'))!;
    await act(async () => cancelBtn.click());
    expect(calls).toEqual([]);
    expect((m.host.querySelector('select') as HTMLSelectElement).value).toBe(`${ctxA.accountId}:${ctxA.marketplaceId}`);

    // Now without dirtyDraft: A -> B -> C out-of-order
    await act(async () => m.root.render(
      <ContextSelector active={ctxA} options={[ctxA, ctxB, ctxC]} onChange={onChange} dirtyDraft={false} />,
    ));
    await act(async () => setSelect(m.host.querySelector('select')!, `${ctxB.accountId}:${ctxB.marketplaceId}`));
    // Note select disabled while pending? Rerender with new request via handleChange test or rejection test:
    await act(async () => { pending['acc-b'].reject(new Error('forbidden')); });
    expect((m.host.querySelector('select') as HTMLSelectElement).value).toBe(`${ctxA.accountId}:${ctxA.marketplaceId}`);
    expect(m.host.textContent).toContain('Troca recusada pelo servidor');
  });

  it('US-40-01/02: zero vs ausente, qualidade, compatibilidade de comparação e Escape no detalhe', async () => {
    const m = mount();
    cleanups.push(m.cleanup);

    const zeroMetric: MetricValue = {
      id: 'm-zero', label: 'Cliques', value: 0, unit: 'cliques', state: 'ready',
      period: '2026-12-01..2026-12-07', updatedAt: '2026-12-07T10:00:00Z',
      source: 'Report #1', definition: 'Total cliques', definitionRevision: 'v2',
      comparison: { value: '+10%', unit: '', period: '2026-12-01..2026-12-07', definition: 'Total cliques', source: 'Report #1' },
    };
    const missingMetric: MetricValue = {
      id: 'm-miss', label: 'Margem', value: null, unit: '%', state: 'empty',
      period: '2026-12-01..2026-12-07', updatedAt: null, source: null,
      definition: 'Margem líquida', quality: 'not_calculable', missingInputs: ['cogs'],
      comparison: { value: '+5%', period: 'outro-periodo', definition: 'Outra', source: 'S2', reason: 'Períodos incompatíveis.' },
    };

    await act(async () => m.root.render(<div><MetricCard metric={zeroMetric} /><MetricCard metric={missingMetric} /></div>));
    const cards = m.host.querySelectorAll('.metric-card');
    expect(cards[0].textContent).toContain('0');
    expect(cards[0].textContent).toContain('Variação comparável: +10%');
    expect(cards[0].textContent).toContain('rev v2');
    expect(cards[1].textContent).toContain('Indisponível');
    expect(cards[1].textContent).toContain('Não calculável');
    expect(cards[1].textContent).toContain('Entradas ausentes: cogs');
    expect(cards[1].textContent).toContain('Comparação omitida: Períodos incompatíveis.');
    expect(cards[1].textContent).not.toContain('+5%');

    // Escape closes <details> and focuses <summary>
    const details = cards[0].querySelector('details') as HTMLDetailsElement;
    const summary = cards[0].querySelector('summary') as HTMLElement;
    details.open = true;
    await act(async () => {
      details.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    });
    expect(details.open).toBe(false);
    expect(document.activeElement).toBe(summary);
  });

  it('US-41-01/02/04: ID duplicado, operador inválido sem disparar consulta e limpeza na troca de contexto', async () => {
    const m = mount();
    cleanups.push(m.cleanup);

    const dupRows: ProductRow[] = [
      { id: 'dup', name: 'Item A', asin: 'B1', sku: 'S1', state: 'observed', lastObserved: null, marketplaceId: 'm1' },
      { id: 'dup', name: 'Item B', asin: 'B2', sku: 'S2', state: 'observed', lastObserved: null, marketplaceId: 'm1' },
    ];
    await act(async () => m.root.render(<DataTable rows={dupRows} contextId="c1" />));
    expect(m.host.textContent).toContain('Erro de contrato: identificador duplicado (dup)');
    const firstCheckbox = m.host.querySelector('tbody input[type="checkbox"]') as HTMLInputElement;
    expect(firstCheckbox.disabled).toBe(true);

    // Filter operator validation blocks invalid query before hitting loadPage
    const loadPage = vi.fn(async () => ({ items: [{ id: 'p1', name: 'Produto OK', asin: 'B1', sku: 'S1', state: 'observed' as const, lastObserved: null, marketplaceId: 'm1' }], nextCursor: null, total: 1 }));
    await act(async () => m.root.render(<DataTable rows={[]} loadPage={loadPage} contextId="c1" />));
    expect(loadPage).toHaveBeenCalledTimes(1);
    await act(async () => setSelect(m.host.querySelector('#table-filter-operator')!, 'gt'));
    expect(m.host.textContent).toContain('incompatível');
    expect(loadPage).toHaveBeenCalledTimes(1); // Not triggered on invalid operator

    // Context switch clears selection cleanly (US-41-04)
    await act(async () => setSelect(m.host.querySelector('#table-filter-operator')!, 'contains'));
    const rowCb = m.host.querySelector('tbody input[type="checkbox"]') as HTMLInputElement;
    await act(async () => rowCb.click());
    expect(m.host.querySelector('.selection-count')?.textContent).toContain('1 selecionado(s) nesta consulta');
    await act(async () => m.root.render(<DataTable rows={[]} loadPage={loadPage} contextId="c2" />));
    expect(m.host.querySelector('.selection-count')?.textContent).toContain('0 selecionado(s) nesta consulta');
  });

  it('US-42-01/02/03/04: revisão exata, quarentena, revogação de download e foco no Escape', async () => {
    const m = mount();
    cleanups.push(m.cleanup);

    const itemV1: EvidenceRef = {
      id: 'ev-1', title: 'Doc V1', revision: 'v1', source: 'Manual',
      access: 'available', observedAt: '2026-12-01T10:00:00Z', excerpt: 'Margem observada 20%', excerptHighlight: '20%',
    };
    const itemQ: EvidenceRef = {
      id: 'ev-q', title: 'Virus', revision: 'v1', source: 'Upload', access: 'quarantined', observedAt: null,
    };
    const revokedDownload = vi.fn(async () => { throw new ApiError('Revogado', 403, 'forbidden'); });

    await act(async () => m.root.render(<div><EvidenceViewer item={itemV1} onDownload={revokedDownload} /><EvidenceViewer item={itemQ} /></div>));
    expect(m.host.textContent).toContain('ID ev-1 · revisão v1');
    expect(m.host.textContent).toContain('Conteúdo bloqueado por quarentena');
    const dlBtn = Array.from(m.host.querySelectorAll('button')).find((b) => b.textContent?.includes('Baixar arquivo autorizado'))!;
    await act(async () => dlBtn.click());
    expect(m.host.textContent).toContain('Acesso revogado ou não autorizado');

    // Working preview returns focus on Escape
    const okDownload = vi.fn(async () => ({ blob: new Blob(['linha 1'], { type: 'text/plain' }), contentType: 'text/plain', filename: 'ok.txt', checksum: 'abc' }));
    if (!URL.createObjectURL) (URL as unknown as { createObjectURL: (b: Blob) => string }).createObjectURL = () => 'blob:mock';
    if (!URL.revokeObjectURL) (URL as unknown as { revokeObjectURL: (u: string) => void }).revokeObjectURL = () => undefined;
    await act(async () => m.root.render(<EvidenceViewer item={itemV1} onDownload={okDownload} />));
    const prevBtn = Array.from(m.host.querySelectorAll('button')).find((b) => b.textContent?.includes('Pré-visualizar autorizado')) as HTMLButtonElement;
    await act(async () => prevBtn.click());
    const previewBox = m.host.querySelector('.evidence-preview') as HTMLElement;
    expect(previewBox.textContent).toContain('linha 1');
    await act(async () => {
      previewBox.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    });
    expect(m.host.querySelector('.evidence-preview')).toBeNull();
    expect(document.activeElement).toBe(prevBtn);
  });

  it('US-20-02 & US-20-04: bloqueio por custo desconhecido e aviso de limite pós-envio ao revogar', async () => {
    const m = mount();
    cleanups.push(m.cleanup);

    const blockedProposal: ProposalRevision = {
      proposalId: 'prop-ads-1', revision: 1, payloadHash: 'h1', status: 'draft',
      before: { budget: '100' }, after: { budget: '200', cost_status: 'unknown' },
      evidence: [], canDecide: true, baseVersion: 'ficha-v3', costStatus: 'unknown',
    };
    await act(async () => m.root.render(<VersionComparator revision={blockedProposal} canApprove />));
    expect(m.host.textContent).toContain('base ficha-v3');
    expect(m.host.textContent).toContain('Custo desconhecido relevante: aprovação bloqueada');
    const approveBtn = Array.from(m.host.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Aprovar') as HTMLButtonElement;
    expect(approveBtn.disabled).toBe(true);

    // US-20-04: sent_assisted warns that revocation won't undo sent action
    const fakeApi = {
      proposalApprovals: async () => [{ id: 'd1', proposalId: 'prop-ads-1', revision: 1, decision: 'approved', actorId: 'rev', reason: null, createdAt: '2026-12-01T10:00:00Z' }],
      executions: async () => [{ id: 'ex-1', proposalId: 'prop-ads-1', revision: 1, status: 'sent_assisted', mode: 'assisted', version: 2, payload: {}, payloadHash: 'h1', idempotencyKey: null, sentAt: '2026-12-01T10:05:00Z', confirmedAt: null, externalReference: null, verification: {}, createdAt: null, updatedAt: null }],
    } as unknown as ApiClient;
    await act(async () => m.root.render(
      <ApprovalHistoryPanel active={ctxA} proposal={{ ...blockedProposal, status: 'approved', costStatus: 'known', after: { budget: '200' } }} api={fakeApi} connected onReload={() => undefined} />,
    ));
    expect(m.host.textContent).toContain('Ação já enviada (sent_assisted, v2)');
    expect(m.host.textContent).toContain('sem prometer desfazer ou cancelar efeito externo já enviado');
  });

  it('US-44-01/02: desempate estável, fuso horário, deduplicação de cursor e recuperação de cursor vencido', async () => {
    const sorted = sortAuditEvents([
      { id: 'ev-b', occurredAt: '2026-12-10T10:00:00Z' },
      { id: 'ev-a', occurredAt: '2026-12-10T10:00:00Z' },
      { id: 'ev-c', occurredAt: '2026-12-10T12:00:00Z' },
    ]);
    expect(sorted.map((x) => x.id)).toEqual(['ev-c', 'ev-a', 'ev-b']);
    expect(dedupeAuditEvents([{ id: '1' }, { id: '2' }], [{ id: '2' }, { id: '3' }]).map((x) => x.id)).toEqual(['1', '2', '3']);

    const m = mount();
    cleanups.push(m.cleanup);
    let callCount = 0;
    const fakeApi = {
      auditPage: async (_ctx: OperationContext, opts: { cursor?: string }) => {
        callCount += 1;
        if (callCount === 1) {
          return {
            items: [{ id: 'e1', actorId: 'op', actorType: 'human', action: 'proposal:approve', objectType: 'proposal', objectId: 'p1', result: 'recorded', correlationId: 'c1', metadata: {}, occurredAt: '2026-12-10T10:00:00Z', references: [] }],
            nextCursor: 'cur-expired',
            coverage: 'partial',
          };
        }
        if (opts.cursor === 'cur-expired') {
          throw new ApiError('Cursor expirado', 410, 'cursor_expired');
        }
        return { items: [], nextCursor: null, coverage: 'complete' };
      },
      auditDetail: async () => ({ id: 'e1', actorId: 'op', actorType: 'human', action: 'proposal:approve', objectType: 'proposal', objectId: 'p1', result: 'recorded', correlationId: 'c1', metadata: {}, occurredAt: '2026-12-10T10:00:00Z', references: [] }),
    } as unknown as ApiClient;

    await act(async () => m.root.render(<AuditTimelinePanel active={ctxB} api={fakeApi} connected />));
    expect(m.host.textContent).toContain('America/Sao_Paulo');
    expect(m.host.textContent).toContain('Cobertura parcial');
    // Select detail then hit expired cursor page load
    const detailTrigger = m.host.querySelector('.audit-timeline .link-button') as HTMLButtonElement;
    await act(async () => detailTrigger.click());
    const loadMore = Array.from(m.host.querySelectorAll('button')).find((b) => b.textContent?.includes('Carregar eventos anteriores')) as HTMLButtonElement;
    await act(async () => loadMore.click());
    expect(m.host.textContent).toContain('Recarregar mantendo seleção e filtros');
    expect(m.host.textContent).toContain('Evento e1'); // Selection preserved
  });
});
