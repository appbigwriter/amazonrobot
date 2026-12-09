import type { EvidenceRef, MetricValue, OperationContext, ProductRow, ProposalRevision } from './domain';

/** Fixture de demonstração local. Não representa uma conta Amazon nem dados de produção. */
export const contexts: OperationContext[] = [
  { id: 'op-demo', accountId: 'acct-demo', accountName: 'Conta de demonstração', marketplaceId: 'br', marketplaceName: 'Brasil', currency: 'BRL', timezone: 'America/Sao_Paulo', permission: 'operate' },
  { id: 'op-read', accountId: 'acct-read', accountName: 'Conta somente leitura (demo)', marketplaceId: 'us', marketplaceName: 'Estados Unidos', currency: 'USD', timezone: 'America/New_York', permission: 'read' },
];

export const metrics: MetricValue[] = [
  { id: 'revenue', label: 'Receita observada', value: 0, formattedValue: 'R$ 0,00', unit: 'BRL', state: 'ready', period: 'Período de demonstração', updatedAt: '2026-12-08T13:00:00Z', source: 'Fixture local · não conectado', definition: 'Soma de pedidos confirmados no período.', coverage: 'Nenhuma fonte real conectada.' },
  { id: 'visits', label: 'Visitas', value: null, unit: 'visitas', state: 'empty', period: 'Período de demonstração', updatedAt: null, source: null, definition: 'Sessões elegíveis para o período.', note: 'Denominador ausente: não calcular conversão.' },
  { id: 'conversion', label: 'Conversão', value: null, unit: '%', state: 'empty', period: 'Período de demonstração', updatedAt: null, source: null, definition: 'Pedidos ÷ visitas, com mesma cobertura e período.', note: 'Indisponível enquanto visitas não estiverem disponíveis.' },
  { id: 'margin', label: 'Margem', value: null, unit: 'BRL', state: 'stale', period: 'Última observação local', updatedAt: '2026-12-01T13:00:00Z', source: 'Fixture local · desatualizada', definition: 'Receita menos custos confirmados.', note: 'Custos ausentes; valor não deve orientar decisão.' },
];

export const products: ProductRow[] = [
  { id: 'product-demo-1', name: 'Produto de demonstração', asin: 'ASIN-DEMO', sku: 'SKU-DEMO-BR', state: 'observed', lastObserved: null, marketplaceId: 'br' },
  { id: 'product-demo-2', name: 'Produto sem cobertura', asin: 'ASIN-UNKNOWN', sku: 'SKU-UNKNOWN-US', state: 'unknown', lastObserved: null, marketplaceId: 'us' },
];

export const evidence: EvidenceRef[] = [
  { id: 'ev-demo-1', title: 'Nenhuma evidência conectada', revision: 'local-0', source: 'Fixture de desenvolvimento', access: 'unavailable', observedAt: null, excerpt: 'A origem real será exibida quando um conector autorizado estiver disponível.' },
  { id: 'ev-demo-2', title: 'Referência sem permissão', revision: 'remote-1', source: 'Origem não acessível', access: 'forbidden', observedAt: null },
];

export const proposal: ProposalRevision = {
  proposalId: 'proposal-demo', revision: 1, payloadHash: 'fixture-hash-1', status: 'pending',
  before: { titulo: 'Título observado (fixture)' }, after: { titulo: 'Título proposto (fixture)' }, evidence, canDecide: false,
};
