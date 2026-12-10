import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ApiCase, AuditEvent } from '../../ui/api';
import type { EvidenceRef, ProductRow } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { casePlanLabel, caseStatusClass, caseStatusLabel } from '../../ui/case';
import { auditResultClass, auditResultLabel } from '../../ui/audit';
import { StateView } from '../../ui/components';

const transitions: Record<string, string[]> = { detected: ['investigating', 'waiting_information'], investigating: ['prepared', 'blocked'], prepared: ['awaiting_approval', 'executing'], awaiting_approval: ['executing', 'blocked'], executing: ['verification', 'execution_failed'], verification: ['completed', 'investigating'], completed: ['investigating'], waiting_information: ['investigating', 'blocked'], blocked: ['investigating', 'cancelled'], execution_failed: ['investigating', 'cancelled'] };

export function CaseLifecyclePanel({ active, cases, products = [], evidence = [], initialCaseId, api, connected, onReload }: { active: OperationContext | null; cases: ApiCase[]; products?: ProductRow[]; evidence?: EvidenceRef[]; initialCaseId?: string; api: ApiClient; connected: boolean; onReload: () => void }) {
  const [caseId, setCaseId] = useState(cases[0]?.id ?? '');
  const [detail, setDetail] = useState<ApiCase | null>(null);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [timeline, setTimeline] = useState<AuditEvent[]>([]);
  const [timelineStatus, setTimelineStatus] = useState<'idle' | 'loading' | 'error'>('idle');
  const [newReport, setNewReport] = useState('');
  const [newHypothesis, setNewHypothesis] = useState('');
  const [newProductIds, setNewProductIds] = useState<string[]>([]);
  const [newPeriodFrom, setNewPeriodFrom] = useState('');
  const [newPeriodTo, setNewPeriodTo] = useState('');
  const [newEvidenceIds, setNewEvidenceIds] = useState<string[]>([]);
  const [completionEvidenceRefs, setCompletionEvidenceRefs] = useState('');
  const [reopenEvidenceRefs, setReopenEvidenceRefs] = useState('');
  const messageRef = useRef<HTMLDivElement | null>(null);
  const detailRef = useRef<HTMLDivElement | null>(null);
  const scopeKey = active ? contextKey(active) : '';
  const selected = detail ?? cases.find((item) => item.id === caseId) ?? null;
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));

  useEffect(() => { setCaseId((current) => initialCaseId && cases.some((item) => item.id === initialCaseId) ? initialCaseId : cases.some((item) => item.id === current) ? current : cases[0]?.id ?? ''); setDetail(null); setMessage(''); setStatus('idle'); }, [scopeKey, cases, initialCaseId]);
  useEffect(() => { let cancelled = false; if (!active || !connected || !caseId) return () => { cancelled = true; }; setDetail(null); setStatus('loading'); void api.caseDetail(active, caseId).then((value) => { if (!cancelled) { setDetail(value); setStatus('idle'); } }).catch((error) => { if (!cancelled) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o caso.'); } }); return () => { cancelled = true; }; }, [scopeKey, caseId, connected, api]);
  useEffect(() => { let cancelled = false; setTimeline([]); if (!active || !connected || !caseId) return () => { cancelled = true; }; setTimelineStatus('loading'); void api.auditPage(active, { limit: 50, objectType: 'case' }).then((page) => { if (!cancelled) { setTimeline(page.items.filter((item) => item.objectId === caseId)); setTimelineStatus('idle'); } }).catch(() => { if (!cancelled) setTimelineStatus('error'); }); return () => { cancelled = true; }; }, [scopeKey, caseId, connected, api]);
  useEffect(() => { if (status === 'error' || (status === 'idle' && message)) messageRef.current?.focus(); else if (status === 'idle' && selected) detailRef.current?.focus(); }, [status, message, selected]);

  async function createCase(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canOperate || !newReport.trim() || !newHypothesis.trim()) return;
    setStatus('saving'); setMessage('Criando caso manual…');
    try {
      const created = await api.createCase(active, { report: newReport.trim(), hypothesis: newHypothesis.trim(), productIds: newProductIds, period: newPeriodFrom && newPeriodTo ? { from: newPeriodFrom, to: newPeriodTo } : undefined, evidenceIds: newEvidenceIds });
      setNewReport(''); setNewHypothesis(''); setNewProductIds([]); setNewPeriodFrom(''); setNewPeriodTo(''); setNewEvidenceIds([]); setCaseId(created.id); setDetail(created); setStatus('idle');
      setMessage(`Caso ${created.id} criado.`);
      onReload();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível criar o caso.');
    }
  }

  async function transition(nextStatus: string) {
    if (!active || !selected || !canOperate) return;
    setStatus('saving'); setMessage('Validando transição no servidor…');
    const evidenceRefs = nextStatus === 'completed'
      ? completionEvidenceRefs.split(',').map((value) => value.trim()).filter(Boolean)
      : nextStatus === 'investigating' && selected.status === 'completed'
        ? reopenEvidenceRefs.split(',').map((value) => value.trim()).filter(Boolean)
        : [];
    if (nextStatus === 'completed' && evidenceRefs.length === 0) { setStatus('idle'); setMessage('Conclusão exige ao menos uma evidência persistida.'); return; }
    if (nextStatus === 'investigating' && selected.status === 'completed' && evidenceRefs.length === 0) { setMessage('Reabertura exige ao menos uma evidência persistida.'); return; }
    try { const updated = await api.transitionCase(active, selected.id, nextStatus, selected.version, nextStatus === 'completed', evidenceRefs, nextStatus === 'completed' ? { owner_id: 'operator_ui', next_action: 'Revalidar indicadores e evidências do caso' } : undefined); setDetail(updated); setCompletionEvidenceRefs(''); setReopenEvidenceRefs(''); setStatus('idle'); setMessage(`Caso atualizado para ${caseStatusLabel(updated.status)}.`); onReload(); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError && error.status === 409 ? 'O caso mudou no servidor. Atualize para consultar a versão mais recente.' : error instanceof ApiError ? error.message : 'Não foi possível atualizar o caso.'); }
  }

  return <section className="panel" aria-busy={status === 'loading' || status === 'saving' || timelineStatus === 'loading'}>
    <div className="panel-heading"><div><h2>Ciclo de vida dos casos</h2><p className="muted">Transições usam a versão persistida e não alteram a Amazon.</p></div><button className="button button-subtle" onClick={onReload} disabled={!connected || status === 'saving'}>Atualizar</button></div>
    {!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar casos.</StateView> : <>
      {cases.length === 0 ? <StateView state="empty">Nenhum caso persistido neste contexto.</StateView> : <>
        <label>Caso<select value={caseId} onChange={(event) => setCaseId(event.target.value)} disabled={status === 'saving'}>{cases.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
        {status === 'loading' && <StateView state="loading">Consultando versão atual…</StateView>}
        {status === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => { if (active && caseId) { setStatus('loading'); void api.caseDetail(active, caseId).then((value) => { setDetail(value); setStatus('idle'); setMessage(''); }).catch((error) => { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o caso.'); }); } }}>{message}</StateView></div>}
        {selected && status !== 'loading' && <div ref={detailRef} tabIndex={-1} className="case-detail" aria-live="polite"><div className="panel-heading"><div><h3>{selected.title}</h3><p className="muted">Versão {selected.version} · {caseStatusLabel(selected.status)}{selected.verified ? ' · verificado' : ''}</p></div><span className={`status-chip ${caseStatusClass(selected.status)}`}>{selected.verified ? 'Evidência aprovada' : 'Verificação pendente'}</span></div><p className={selected.status === 'blocked' ? 'error-text' : 'muted'}>{casePlanLabel(selected.status, selected.nextAction)}</p>{selected.report && <p><strong>Relato:</strong> {selected.report}</p>}{selected.hypothesis && <p><strong>Hipótese:</strong> {selected.hypothesis}</p>}{selected.scope && <div className="state state-pending"><strong>Escopo</strong><br />Produtos: {Array.isArray(selected.scope.product_ids) && selected.scope.product_ids.length ? selected.scope.product_ids.join(' · ') : 'todos os produtos do contexto'}{selected.scope.period && typeof selected.scope.period === 'object' ? ` · Período: ${String((selected.scope.period as Record<string, unknown>).from ?? '')} a ${String((selected.scope.period as Record<string, unknown>).to ?? '')}` : ''}<br />Evidências: {selected.evidenceRefs?.length ? selected.evidenceRefs.join(' · ') : 'nenhuma'}</div>}{selected.status === 'verification' && canOperate && <label>Evidências para concluir (IDs persistidos, separados por vírgula)<input value={completionEvidenceRefs} onChange={(event) => setCompletionEvidenceRefs(event.target.value)} placeholder="evidence-id-1, evidence-id-2" /></label>}{selected.status === 'completed' && canOperate && <label>Evidências para reabrir (IDs persistidos, separados por vírgula)<input value={reopenEvidenceRefs} onChange={(event) => setReopenEvidenceRefs(event.target.value)} placeholder="evidence-id-1, evidence-id-2" /></label>}<div className="button-row">{(transitions[selected.status] ?? []).map((nextStatus) => <button key={nextStatus} className={nextStatus === 'completed' ? 'button button-primary' : 'button button-subtle'} disabled={!canOperate || status === 'saving'} onClick={() => void transition(nextStatus)}>{caseStatusLabel(nextStatus)}</button>)}</div><div className="case-timeline"><h3>Timeline auditada</h3>{timelineStatus === 'error' ? <p className="muted">Timeline indisponível; o detalhe do caso continua consultável.</p> : timelineStatus === 'loading' ? <StateView state="loading">Consultando eventos do caso…</StateView> : timeline.length === 0 ? <StateView state="empty">Nenhum evento de auditoria retornado para este caso.</StateView> : <ol className="audit-timeline">{timeline.map((event) => <li key={event.id}><strong>{event.action}</strong><span className={`status-chip ${auditResultClass(event.result)}`}>{auditResultLabel(event.result)} · {event.occurredAt ?? 'data não informada'}</span><small>{event.actorId ?? 'ator não informado'}</small></li>)}</ol>}</div></div>}
      </>}
      {canOperate && <form className="form-grid" style={{ marginTop: 16 }} onSubmit={(event) => void createCase(event)}><h3>Abrir caso manual</h3><div className="two-column"><label>Relato / sintoma<input value={newReport} onChange={(e) => setNewReport(e.target.value)} placeholder="Descreva o problema observado" required disabled={status === 'saving'} /></label><label>Hipótese inicial<input value={newHypothesis} onChange={(e) => setNewHypothesis(e.target.value)} placeholder="Hipótese a investigar" required disabled={status === 'saving'} /></label><label>Produtos no escopo<select multiple value={newProductIds} onChange={(e) => setNewProductIds(Array.from(e.target.selectedOptions, (option) => option.value))} disabled={status === 'saving'}>{products.length ? products.map((product) => <option key={product.id} value={product.id}>{product.name} · {product.sku ?? product.id}</option>) : <option disabled>Nenhum produto disponível</option>}</select><small className="muted">Use Ctrl/Cmd para selecionar mais de um.</small></label><label>Evidências no escopo<select multiple value={newEvidenceIds} onChange={(e) => setNewEvidenceIds(Array.from(e.target.selectedOptions, (option) => option.value))} disabled={status === 'saving'}>{evidence.filter((item) => item.access === 'available').length ? evidence.filter((item) => item.access === 'available').map((item) => <option key={item.id} value={item.id}>{item.title} · {item.id}</option>) : <option disabled>Nenhuma evidência ativa</option>}</select></label><label>Período inicial<input type="date" value={newPeriodFrom} onChange={(e) => setNewPeriodFrom(e.target.value)} disabled={status === 'saving'} /></label><label>Período final<input type="date" value={newPeriodTo} min={newPeriodFrom || undefined} onChange={(e) => setNewPeriodTo(e.target.value)} disabled={status === 'saving'} /></label></div><button className="button button-primary" disabled={status === 'saving' || !newReport.trim() || !newHypothesis.trim() || Boolean(newPeriodFrom) !== Boolean(newPeriodTo)}>Abrir caso</button></form>}
    </>}
    {message && status !== 'error' && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role="status">{message}</p></div>}
    {!canOperate && connected && cases.length > 0 && <p className="muted">Somente operador/admin pode criar ou solicitar transições; o servidor revalida a permissão.</p>}
  </section>;
}
