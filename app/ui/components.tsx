import { useEffect, useId, useMemo, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { actionAvailability, contextKey, decisionCanSubmit, decisionFailureState, metricDisplay, nextTableQuery, sortRows } from './domain';
import type { ContextSwitchState, EvidenceRef, MetricValue, OperationContext, ProductRow, ProposalRevision, TableQuery } from './domain';
import { contexts, evidence, metrics, products, proposal } from './fixtures';
import { ApiError } from './api';

export function StateView({ state, children, onRetry }: { state: 'loading' | 'empty' | 'error' | 'stale' | 'forbidden' | 'partial'; children?: ReactNode; onRetry?: () => void }) {
  const messages = { loading: 'Carregando dados…', empty: 'Ainda não há dados para este contexto.', error: 'Não foi possível consultar este bloco.', stale: 'Dados desatualizados — confirme antes de decidir.', forbidden: 'Sem permissão para exibir este conteúdo.', partial: 'Dados parciais — algumas fontes ainda faltam.' };
  return <div className={`state state-${state}`} role={state === 'error' ? 'alert' : 'status'}>
    <span className="state-dot" aria-hidden="true" /> <span>{messages[state]}</span>
    {children}
    {onRetry && state === 'error' && <button className="button button-subtle" onClick={onRetry}>Tentar novamente</button>}
  </div>;
}

export function ContextSelector({ active, options = contexts, onChange }: { active: OperationContext | null; options?: OperationContext[]; onChange: (next: OperationContext) => Promise<void> }) {
  const available = options;
  const fallbackActive = active ?? available[0] ?? null;
  const [state, setState] = useState<ContextSwitchState>({ active: fallbackActive as OperationContext, requested: null, requestId: 0, status: 'idle' });
  const [notice, setNotice] = useState('');
  const selectId = useId();
  useEffect(() => { if (active) setState((current) => ({ ...current, active })); }, [active]);
  async function handleChange(value: string) {
    const next = available.find((item) => contextKey(item) === value);
    if (!next || contextKey(next) === contextKey(state.active)) return;
    const requestId = state.requestId + 1;
    setState({ active: state.active, requested: next, requestId, status: 'pending' });
    setNotice(`Solicitando contexto ${next.accountName} · ${next.marketplaceName}.`);
    try { await onChange(next); setState({ active: next, requested: null, requestId, status: 'idle' }); setNotice('Contexto confirmado; filtros incompatíveis foram removidos.'); }
    catch { setState({ active: state.active, requested: null, requestId, status: 'error' }); setNotice('Troca recusada pelo servidor; o contexto anterior permanece ativo.'); }
  }
  return <div className="context-control">
    <label htmlFor={selectId}>Contexto ativo</label>
    <select id={selectId} value={state.requested ? contextKey(state.requested) : state.active ? contextKey(state.active) : ''} onChange={(event) => void handleChange(event.target.value)} disabled={state.status === 'pending' || available.length === 0} aria-describedby={`${selectId}-status`}>
      {available.length === 0 ? <option value="">Nenhum contexto autorizado</option> : available.map((item) => <option key={contextKey(item)} value={contextKey(item)}>{item.accountName} · {item.marketplaceName}</option>)}
    </select>
    <span id={`${selectId}-status`} className="context-status" aria-live="polite">{state.status === 'pending' ? 'Validando…' : notice}</span>
    <span className="context-meta">{state.active ? `${state.active.currency} · ${state.active.timezone}` : 'Sem contexto ativo'}</span>
  </div>;
}

export function MetricCard({ metric }: { metric: MetricValue }) {
  return <article className="metric-card" aria-label={metric.label}>
    <div className="metric-heading"><span>{metric.label}</span><span className={`status-chip status-${metric.state}`}>{metric.state === 'ready' ? 'Disponível' : metric.state === 'stale' ? 'Atrasado' : metric.state === 'empty' ? 'Indisponível' : metric.state}</span></div>
    <strong className="metric-value">{metricDisplay(metric)}</strong>
    <div className="metric-meta">{metric.unit} · {metric.period}</div>
      {metric.coverage && <p className="metric-note">Cobertura: {metric.coverage}</p>}
    {metric.note && <p className="metric-note">{metric.note}</p>}
    <details><summary>Definição e origem</summary><p>{metric.definition}</p><p>{metric.source ?? 'Origem não disponível.'}{metric.updatedAt ? ` · atualizado em ${new Date(metric.updatedAt).toLocaleString('pt-BR')}` : ''}</p></details>
  </article>;
}

export function DataTable({ rows, onSelect }: { rows: ProductRow[]; onSelect?: (row: ProductRow) => void }) {
  const [query, setQuery] = useState<TableQuery>({ search: '', sortBy: 'name', direction: 'asc', page: 1, pageSize: 10, selectedIds: [], queryVersion: 0 });
  const filtered = useMemo(() => {
    const searched = rows.filter((row) => `${row.name} ${row.asin} ${row.sku}`.toLowerCase().includes(query.search.toLowerCase()));
    return sortRows(searched as unknown as Record<string, unknown>[], query.sortBy, query.direction) as unknown as ProductRow[];
  }, [rows, query.search, query.sortBy, query.direction]);
  const pages = Math.max(1, Math.ceil(filtered.length / query.pageSize));
  const visible = filtered.slice((query.page - 1) * query.pageSize, query.page * query.pageSize);
  const allVisibleSelected = visible.length > 0 && visible.every((row) => query.selectedIds.includes(row.id));
  function toggleAll() { const selectedIds = allVisibleSelected ? query.selectedIds.filter((id) => !visible.some((row) => row.id === id)) : [...new Set([...query.selectedIds, ...visible.map((row) => row.id)])]; setQuery(nextTableQuery(query, { selectedIds })); }
  function toggle(id: string) { const selectedIds = query.selectedIds.includes(id) ? query.selectedIds.filter((item) => item !== id) : [...query.selectedIds, id]; setQuery(nextTableQuery(query, { selectedIds })); }
  function sortBy(sortBy: string) { setQuery(nextTableQuery(query, { sortBy, direction: query.sortBy === sortBy && query.direction === 'asc' ? 'desc' : 'asc' })); }
  return <section className="table-shell" aria-label="Produtos">
    <div className="table-toolbar"><label htmlFor="table-search">Pesquisar produtos</label><input id="table-search" value={query.search} onChange={(event) => setQuery(nextTableQuery(query, { search: event.target.value }))} placeholder="Nome, ASIN ou SKU" /><span className="selection-count" aria-live="polite">{query.selectedIds.length} selecionado(s)</span></div>
    <div className="table-scroll"><table><caption className="sr-only">Produtos no contexto autorizado</caption><thead><tr><th><input type="checkbox" aria-label="Selecionar página" checked={allVisibleSelected} onChange={toggleAll} /></th><th aria-sort={query.sortBy === 'name' ? query.direction === 'asc' ? 'ascending' : 'descending' : 'none'}><button className="sort-button" onClick={() => sortBy('name')}>Produto {query.sortBy === 'name' ? (query.direction === 'asc' ? '↑' : '↓') : ''}</button></th><th>ASIN</th><th>SKU / oferta</th><th>Situação</th><th>Última observação</th></tr></thead><tbody>{visible.length === 0 ? <tr><td colSpan={6}><StateView state="empty" /></td></tr> : visible.map((row) => <tr key={row.id} tabIndex={0} onDoubleClick={() => onSelect?.(row)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelect?.(row); } }}><td><input type="checkbox" aria-label={`Selecionar ${row.name}`} checked={query.selectedIds.includes(row.id)} onChange={() => toggle(row.id)} /></td><td><button className="link-button" onClick={() => onSelect?.(row)}>{row.name}</button></td><td>{row.asin}</td><td>{row.sku}</td><td><span className={`status-chip status-${row.state}`}>{row.state === 'unknown' ? 'Desconhecida' : row.state === 'observed' ? 'Observada' : 'Proposta'}</span></td><td>{row.lastObserved ?? 'Indisponível'}</td></tr>)}</tbody></table></div>
    <div className="table-footer"><span>Página {query.page} de {pages} · total observado: {filtered.length}</span><div><button className="button button-subtle" disabled={query.page <= 1} onClick={() => setQuery(nextTableQuery(query, { page: query.page - 1 }))}>Anterior</button><button className="button button-subtle" disabled={query.page >= pages} onClick={() => setQuery(nextTableQuery(query, { page: query.page + 1 }))}>Próxima</button></div></div>
  </section>;
}

export function EvidenceViewer({ item }: { item: EvidenceRef }) {
  const [notice, setNotice] = useState('');
  const accessLabel = { available: 'Disponível', forbidden: 'Sem permissão', unavailable: 'Origem indisponível', quarantined: 'Em quarentena' }[item.access];
  return <article className="evidence-card"><div className="evidence-heading"><span className="eyebrow">Evidência · revisão {item.revision}</span><span className={`status-chip status-${item.access}`}>{accessLabel}</span></div><h3>{item.title}</h3><p className="muted">Fonte: {item.source} · observado: {item.observedAt ?? 'não disponível'}</p>{item.access === 'available' && item.excerpt ? <p tabIndex={0}>{item.excerpt}</p> : <StateView state={item.access === 'forbidden' ? 'forbidden' : item.access === 'quarantined' ? 'error' : 'empty'}>{item.access === 'unavailable' && item.observedAt ? `Última observação: ${item.observedAt}.` : undefined}</StateView>}{item.access === 'available' && <><button className="button button-subtle" onClick={() => setNotice('Solicitação registrada; o servidor deve revalidar autorização antes do download.')}>Abrir revisão autorizada</button>{notice && <p className="muted" role="status">{notice}</p>}</>}</article>;
}

function displayComparisonValue(value: unknown): string { if (typeof value === 'string') return value; try { return JSON.stringify(value, null, 2) ?? String(value); } catch { return String(value); } }

export function VersionComparator({ revision, onClose, canApprove = false, onApprove }: { revision: ProposalRevision; onClose?: () => void; canApprove?: boolean; onApprove?: (revision: ProposalRevision) => Promise<void> }) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const originRef = useRef<HTMLElement | null>(null);
  const [approvalState, setApprovalState] = useState<'idle' | 'loading' | 'approved' | 'error' | 'unknown'>('idle');
  const [approvalMessage, setApprovalMessage] = useState('');
  useEffect(() => { originRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null; dialogRef.current?.focus(); return () => { originRef.current?.focus(); }; }, []);
  async function approve() { if (!canApprove || !onApprove || approvalState === 'loading') return; setApprovalState('loading'); setApprovalMessage('Validando competência e registrando decisão…'); try { await onApprove(revision); setApprovalState('approved'); setApprovalMessage('Decisão aprovada e registrada. Nenhuma publicação externa foi feita.'); } catch (error) { const retryable = error instanceof ApiError && error.retryable; setApprovalState(decisionFailureState(retryable)); setApprovalMessage(retryable ? 'Não foi possível confirmar o resultado. A decisão permanece desconhecida; recarregue o estado antes de tentar novamente.' : error instanceof Error ? error.message : 'Não foi possível registrar a decisão.'); } }
  const canSubmit = decisionCanSubmit(canApprove, revision.status, approvalState);
  return <div className="dialog-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose?.(); }}><div className="dialog" role="dialog" aria-modal="true" aria-labelledby="compare-title" tabIndex={-1} ref={dialogRef} onKeyDown={(event) => { if (event.key === 'Escape') onClose?.(); }}><div className="dialog-heading"><div><span className="eyebrow">{revision.proposalId} · revisão {revision.revision}</span><h2 id="compare-title">Comparar versão proposta</h2></div><button className="icon-button" aria-label="Fechar comparação" onClick={onClose}>×</button></div><div className="compare-grid"><section><h3>Antes</h3>{Object.entries(revision.before).map(([key, value]) => <p key={key}><strong>{key}</strong><br /><span className="comparison-value">{displayComparisonValue(value)}</span></p>)}</section><section><h3>Depois</h3>{Object.entries(revision.after).map(([key, value]) => <p key={key}><strong>{key}</strong><br /><mark className="comparison-value">{displayComparisonValue(value)}</mark></p>)}</section></div><section className="comparison-evidence"><div className="panel-heading"><h3>Base factual da revisão</h3><span className="status-chip status-empty">{revision.evidence.length} referência(s)</span></div>{revision.evidence.length ? <div className="evidence-list">{revision.evidence.map((item) => <EvidenceViewer item={item} key={item.id} />)}</div> : <StateView state="empty">Nenhuma evidência foi vinculada a esta revisão.</StateView>}<p className="muted">A decisão continua sujeita à autorização e revalidação no servidor; evidência indisponível não é tratada como confirmada.</p></section><div className="dialog-foot"><span className="muted">Identificador {revision.payloadHash} · {revision.status}</span><button className="button button-primary" disabled={!canSubmit} onClick={() => void approve()} title={!canApprove ? 'Somente revisores e administradores podem aprovar.' : revision.status !== 'draft' ? 'Somente rascunhos podem ser aprovados.' : undefined}>{approvalState === 'loading' ? 'Registrando…' : approvalState === 'approved' ? 'Aprovado' : approvalState === 'unknown' ? 'Resultado pendente' : 'Aprovar revisão'}</button></div>{approvalMessage && <p className={`connection-notice ${approvalState === 'error' || approvalState === 'unknown' ? 'error-text' : ''}`} role={approvalState === 'error' || approvalState === 'unknown' ? 'alert' : 'status'}>{approvalMessage}</p>}</div></div>;
}

export function DemoDataBanner({ enabled, connected }: { enabled: boolean; connected: boolean }) { return <div className="demo-banner" role="note"><span aria-hidden="true">ⓘ</span><span>{enabled ? <><strong>Demonstração local ativada.</strong> Nenhuma conta Amazon está conectada; os valores e referências são exemplos identificados e não autorizam alterações externas.</> : connected ? <><strong>Dados conectados.</strong> A origem, contexto e atualização são retornados pela sessão autorizada.</> : <><strong>Modo offline.</strong> A demonstração está desligada; conecte uma sessão autorizada para consultar dados persistidos.</>}</span></div>; }

export function useDemoData() { return { contexts, metrics, products, evidence, proposal }; }

export function PermissionAction({ context, required, children }: { context: OperationContext; required: OperationContext['permission']; children: ReactNode }) { const availability = actionAvailability(context, required); return <button className="button button-primary" disabled={!availability.allowed} title={availability.reason}>{children}</button>; }
