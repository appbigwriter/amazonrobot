import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { AuditEvent, AuditPage } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import { auditCoverageClass, auditCoverageLabel, auditResultClass, auditResultLabel, dedupeAuditEvents, sortAuditEvents } from '../../ui/audit';
import { StateView } from '../../ui/components';

type LoadStatus = 'idle' | 'loading' | 'error' | 'stale' | 'forbidden';
type DetailStatus = 'idle' | 'loading' | 'error' | 'forbidden';

function auditDayLabel(value: string | null): string {
  if (!value) return 'Data não informada';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Data não informada';
  return new Intl.DateTimeFormat('pt-BR', { dateStyle: 'full' }).format(date);
}

export function AuditTimelinePanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [page, setPage] = useState<AuditPage>({ items: [], nextCursor: null, coverage: 'unknown' });
  const [resultFilter, setResultFilter] = useState('');
  const [objectType, setObjectType] = useState('');
  const [correlationId, setCorrelationId] = useState('');
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [liveStream, setLiveStream] = useState(false);
  const [status, setStatus] = useState<LoadStatus>('idle');
  const [message, setMessage] = useState('');
  const [selected, setSelected] = useState<AuditEvent | null>(null);
  const [detailStatus, setDetailStatus] = useState<DetailStatus>('idle');
  const [cursorExpired, setCursorExpired] = useState(false);
  const detailRef = useRef<HTMLElement | null>(null);
  const listRef = useRef<HTMLOListElement | null>(null);
  const originRef = useRef<HTMLButtonElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const loadRequestRef = useRef(0);
  const detailRequestRef = useRef(0);
  const focusTargetRef = useRef<'list' | 'message' | null>(null);
  const scopeKey = active ? contextKey(active) : '';

  async function load(reset: boolean, filterOverride?: { result?: string; objectType?: string; correlationId?: string }) {
    const requestId = ++loadRequestRef.current;
    if (!active || !connected) return;
    if (reset) focusTargetRef.current = 'list';
    setStatus('loading'); setMessage(''); setCursorExpired(false);
    try {
      const next = await api.auditPage(active, { limit: 25, cursor: reset ? undefined : page.nextCursor ?? undefined, result: (filterOverride?.result ?? resultFilter) || undefined, objectType: (filterOverride?.objectType ?? objectType) || undefined, correlationId: (filterOverride?.correlationId ?? correlationId).trim() || undefined });
      if (requestId !== loadRequestRef.current) return;
      setPage((current) => {
        const merged = reset ? next.items : dedupeAuditEvents(current.items, next.items);
        return { ...next, items: sortAuditEvents(merged) };
      });
      if (reset) setSelected(null);
      setStatus('idle');
    } catch (error) {
      if (requestId !== loadRequestRef.current) return;
      const apiError = error instanceof ApiError ? error : null;
      const isExpired = Boolean(!reset && (apiError?.status === 409 || apiError?.status === 410 || apiError?.code.includes('cursor') || apiError?.message.toLowerCase().includes('cursor')));
      setCursorExpired(isExpired);
      if (apiError?.status === 403) setStatus('forbidden');
      else if (page.items.length > 0 || isExpired) setStatus('stale');
      else setStatus('error');
      setMessage(isExpired ? 'Cursor de paginação expirado; recarregue mantendo filtros e seleção.' : (apiError?.message ?? 'Não foi possível consultar a timeline de auditoria.'));
    }
  }

  useEffect(() => {
    loadRequestRef.current += 1; detailRequestRef.current += 1; setPage({ items: [], nextCursor: null, coverage: 'unknown' }); setSelected(null); setDetailStatus('idle'); setStatus('idle'); setResultFilter(''); setObjectType(''); setCorrelationId('');
    void load(true, { result: '', objectType: '', correlationId: '' });
  }, [scopeKey, connected]);
  useEffect(() => { if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [connected]);
  useEffect(() => {
    if (!connected || !autoRefresh) return;
    const timer = window.setInterval(() => { void load(true); }, 30_000);
    return () => window.clearInterval(timer);
  }, [scopeKey, connected, autoRefresh]);

  useEffect(() => {
    if (!active || !connected || !liveStream) return;
    const controller = new AbortController();
    let cancelled = false;
    setStatus('loading');
    void api.auditStream(active, {
      limit: 25,
      result: resultFilter || undefined,
      objectType: objectType || undefined,
      correlationId: correlationId.trim() || undefined,
      intervalSeconds: 5,
      durationSeconds: 60,
    }, (next) => {
      if (cancelled) return;
      setPage(next);
      setStatus('idle');
      setMessage('Auditoria atualizada via streaming.');
    }, controller.signal).catch((error) => {
      if (cancelled || controller.signal.aborted) return;
      const apiError = error instanceof ApiError ? error : null;
      setStatus(apiError?.status === 403 ? 'forbidden' : 'stale');
      setMessage(apiError?.message ?? 'O streaming de auditoria foi interrompido.');
    });
    return () => { cancelled = true; controller.abort(); };
  }, [active, connected, liveStream]);

  useEffect(() => {
    if (selected && detailStatus === 'idle') detailRef.current?.focus();
  }, [selected, detailStatus]);

  useEffect(() => { if (status === 'error' || status === 'stale' || status === 'forbidden' || detailStatus === 'error' || detailStatus === 'forbidden') messageRef.current?.focus(); }, [status, detailStatus]);
  useEffect(() => {
    if (focusTargetRef.current !== 'list' || status !== 'idle') return;
    focusTargetRef.current = null;
    if (page.items.length > 0) listRef.current?.focus();
  }, [status, page.items]);

  useEffect(() => {
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape' || !selected) return;
      event.preventDefault(); detailRequestRef.current += 1; setSelected(null); setDetailStatus('idle');
      setTimeout(() => originRef.current?.focus(), 0);
    }
    document.addEventListener('keydown', closeOnEscape);
    return () => document.removeEventListener('keydown', closeOnEscape);
  }, [selected]);

  async function open(eventId: string, trigger: HTMLButtonElement) {
    if (!active) return;
    const requestId = ++detailRequestRef.current;
    originRef.current = trigger; setDetailStatus('loading'); setMessage('');
    try { const next = await api.auditDetail(active, eventId); if (requestId !== detailRequestRef.current) return; setSelected(next); setDetailStatus('idle'); }
    catch (error) { if (requestId !== detailRequestRef.current) return; const apiError = error instanceof ApiError ? error : null; setDetailStatus(apiError?.status === 403 ? 'forbidden' : 'error'); setMessage(apiError?.message ?? 'Não foi possível consultar o evento.'); }
  }

  function closeDetail() { detailRequestRef.current += 1; setSelected(null); setDetailStatus('idle'); setTimeout(() => originRef.current?.focus(), 0); }
  function applyFilters(event: React.FormEvent) { event.preventDefault(); void load(true); }
  const showItems = status !== 'error' && status !== 'forbidden';

  return <section className="panel" aria-busy={status === 'loading' || detailStatus === 'loading'}>
    <div className="panel-heading"><div><h2>Timeline de auditoria</h2><p className="muted">Eventos do contexto autorizado ({active?.timezone ?? 'UTC'}), com filtros server-side, desempate estável e cursor opaco.</p></div><div className="button-row"><label className="inline-toggle"><input type="checkbox" checked={liveStream} onChange={(event) => { setLiveStream(event.target.checked); if (event.target.checked) setAutoRefresh(false); }} /> Streaming ao vivo (60s)</label><label className="inline-toggle"><input type="checkbox" checked={autoRefresh} onChange={(event) => { setAutoRefresh(event.target.checked); if (event.target.checked) setLiveStream(false); }} /> Atualização automática (30s)</label><span className={`status-chip ${auditCoverageClass(page.coverage)}`}>{auditCoverageLabel(page.coverage)}</span></div></div>
    {!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar a auditoria.</StateView></div> : <>
      <form className="filter-row" onSubmit={applyFilters}><label htmlFor="audit-result-filter">Resultado<input id="audit-result-filter" value={resultFilter} onChange={(event) => setResultFilter(event.target.value)} placeholder="recorded, failed…" /></label><label htmlFor="audit-object-filter">Tipo de objeto<input id="audit-object-filter" value={objectType} onChange={(event) => setObjectType(event.target.value)} placeholder="proposal, task…" /></label><label htmlFor="audit-correlation-filter">Correlação<input id="audit-correlation-filter" value={correlationId} onChange={(event) => setCorrelationId(event.target.value)} placeholder="ID da requisição" /></label><button className="button button-subtle" disabled={status === 'loading'}>Filtrar</button></form>
      {status === 'loading' && page.items.length === 0 && <StateView state="loading">Consultando eventos…</StateView>}
      {status === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => void load(true)}>{message}</StateView></div>}
      {status === 'forbidden' && <div ref={messageRef} tabIndex={-1}><StateView state="forbidden">O servidor não autorizou consultar a auditoria neste contexto.</StateView></div>}
      {status === 'stale' && <div ref={messageRef} tabIndex={-1}><StateView state="stale"><span>{message || 'A leitura mais recente falhou; os eventos exibidos podem estar desatualizados.'}</span><button className="button button-subtle" onClick={() => void load(true)}>{cursorExpired ? 'Recarregar mantendo seleção e filtros' : 'Atualizar auditoria'}</button></StateView></div>}
      {showItems && page.items.length === 0 && status !== 'loading' && status !== 'stale' && <StateView state="empty">Nenhum evento de auditoria neste contexto.</StateView>}
      {showItems && page.items.length > 0 && <ol ref={listRef} tabIndex={-1} className="audit-timeline" aria-live="polite">{Array.from(page.items.reduce((groups, item) => { const key = item.occurredAt ? item.occurredAt.slice(0, 10) : 'unknown'; const group = groups.get(key) ?? []; group.push(item); groups.set(key, group); return groups; }, new Map<string, AuditEvent[]>())).map(([day, items]) => <li className="audit-day" key={day}><h3>{auditDayLabel(items[0]?.occurredAt ?? null)}</h3><ol>{items.map((item) => <li key={item.id}><button className="link-button" aria-haspopup="dialog" aria-expanded={selected?.id === item.id} onClick={(event) => void open(item.id, event.currentTarget)}><strong>{item.action}</strong></button><span>{item.objectType}/{item.objectId} · <span className={`status-chip ${auditResultClass(item.result)}`}>{auditResultLabel(item.result)}</span> · {item.occurredAt ?? 'data não informada'}</span><small>{item.actorId ?? 'ator não informado'} · correlação {item.correlationId ?? 'não informada'}</small></li>)}</ol></li>)}</ol>}
      {showItems && page.nextCursor && <button className="button button-subtle" onClick={() => void load(false)} disabled={status === 'loading'}>{status === 'loading' ? 'Carregando…' : 'Carregar eventos anteriores'}</button>}
      {selected && <article ref={detailRef} className="audit-detail" role="dialog" aria-modal="false" aria-labelledby="audit-detail-title" tabIndex={-1}><div className="panel-heading"><h3 id="audit-detail-title">Evento {selected.id}</h3><div className="button-row"><span className={`status-chip ${auditResultClass(selected.result)}`}>{auditResultLabel(selected.result)}</span><button className="button button-subtle" onClick={closeDetail}>Fechar</button></div></div>{detailStatus === 'loading' && <StateView state="loading">Consultando detalhe do evento…</StateView>}{detailStatus === 'forbidden' && <div ref={messageRef} tabIndex={-1}><StateView state="forbidden">O servidor não autorizou o detalhe deste evento.</StateView></div>}{detailStatus === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => originRef.current && void open(selected.id, originRef.current)}>{message}</StateView></div>}{detailStatus === 'idle' && <><p>{selected.action} · {selected.objectType}/{selected.objectId}</p><p className="muted">Ator: {selected.actorId ?? 'não informado'} · {selected.occurredAt ?? 'data não informada'}</p><pre className="dossier-json">{JSON.stringify(selected.metadata, null, 2)}</pre>{selected.references.length > 0 && <p className="muted">Referências autorizadas: {selected.references.map((reference) => reference.id).join(', ')}</p>}</>}</article>}
    </>}
  </section>;
}
