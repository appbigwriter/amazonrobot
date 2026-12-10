import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { describe, expect, it } from 'vitest';
import { DataTable } from '../../app/ui/components';
import type { ProductRow } from '../../app/ui/domain';

const row = (id: string, name: string): ProductRow => ({
  id, name, asin: `ASIN-${id}`, sku: `SKU-${id}`, state: 'observed',
  lastObserved: null, marketplaceId: 'mkt',
});

describe('DataTable server-side', () => {
  it('preserva cursor por página e reinicia a consulta ao filtrar', async () => {
    (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    const calls: Array<{ cursor?: string; search: string }> = [];
    const host = document.createElement('div');
    document.body.appendChild(host);
    const root = createRoot(host);
    const loadPage = async (options: { cursor?: string; limit: number; search: string }) => {
      calls.push({ cursor: options.cursor, search: options.search });
      return options.cursor
        ? { items: [row('two', 'Produto dois')], nextCursor: null, total: 2 }
        : { items: [row('one', 'Produto um')], nextCursor: 'cursor-2', total: 2 };
    };
    await act(async () => root.render(<DataTable rows={[]} loadPage={loadPage} />));
    expect(host.textContent).toContain('Produto um');
    const next = Array.from(host.querySelectorAll('button')).find((item) => item.textContent?.includes('Próxima')) as HTMLButtonElement;
    await act(async () => next.click());
    expect(host.textContent).toContain('Produto dois');
    expect(calls.map((item) => item.cursor)).toEqual([undefined, 'cursor-2']);
    const search = host.querySelector('#table-search') as HTMLInputElement;
    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set;
      setter?.call(search, 'novo');
      search.dispatchEvent(new Event('input', { bubbles: true }));
    });
    expect(calls.at(-1)).toMatchObject({ cursor: undefined, search: 'novo' });
    root.unmount();
    host.remove();
  });

  it('descarta resposta antiga quando a consulta muda antes do retorno', async () => {
    (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    const pending: Array<(value: { items: ProductRow[]; nextCursor: string | null; total: number }) => void> = [];
    const host = document.createElement('div');
    document.body.appendChild(host);
    const root = createRoot(host);
    const loadPage = (options: { cursor?: string; limit: number; search: string }) => new Promise<{ items: ProductRow[]; nextCursor: string | null; total: number }>((resolve) => {
      pending.push((value) => resolve(value));
      void options;
    });
    await act(async () => root.render(<DataTable rows={[]} loadPage={loadPage} />));
    const search = host.querySelector('#table-search') as HTMLInputElement;
    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set;
      setter?.call(search, 'atual');
      search.dispatchEvent(new Event('input', { bubbles: true }));
    });
    expect(pending).toHaveLength(2);
    await act(async () => pending[0]({ items: [row('old', 'Resposta antiga')], nextCursor: null, total: 1 }));
    expect(host.textContent).not.toContain('Resposta antiga');
    await act(async () => pending[1]({ items: [row('new', 'Resposta atual')], nextCursor: null, total: 1 }));
    expect(host.textContent).toContain('Resposta atual');
    root.unmount();
    host.remove();
  });
});
