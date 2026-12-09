import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ApiCase, AuditEvent } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

const transitions: Record<string, string[]> = {
  detected: ['investigating', 'waiting_information'],
  investigating: ['prepared', 'blocked'],
  prepared: ['awaiting_approval', 'executing'],
  awaiting_approval: ['executing', 'blocked'],
  executing: ['verification', 'execution_failed'],
  verification: ['completed', 'investigating'],
  waiting_information: ['investigating', 'blocked'],
  blocked: ['investigating', 'cancelled'],
  execution_failed: ['investigating', 'cancelled'],
};
const labels: Record<string, string> = { detected: 'Detectado', investigating: 'Em investigação', prepared: 'Preparado', awaiting_approval: 'Aguardando aprovação', executing: 'Em execução', verification: 'Em verificação', waiting_information: 'Aguardando informação', blocked: 'Bloqueado', execution_failed: 'Execução falhou', completed: 'Concluído', cancelled: 'Cancelado' };

export function CaseLifecyclePanel({ active, cases, api, connected, onReload }: { active: OperationContext | null; cases: ApiCase[]; api: ApiClient; connected: boolean; onReload: () => void }) {
  const [caseId, setCaseId] = useState(cases[0]?.id ?? '');
  const [detail, setDetail] = useState<ApiCase | null>(null);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [timeline, setTimeline] = useState<AuditEvent[]>([]);
  const [timelineStatus, setTimelineStatus] = useState<'idle' | 'loading' | 'error'>('idle');
  const selected = detail ?? cases.find((item) => item.id === caseId) ?? null;
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));

  useEffect(() => { setCaseId((current) => cases.some((item) => item.id === current) ? current : cases[0]?.id ?? ''); setDetail(null); setMessage(''); setStatus('idle'); }, [active?.id, cases]);
  useEffect(() => {
    let cancelled = false;
    if (!active || !connected || !caseId) return () => { cancelled = true; };
    setDetail(null); setStatus('loading');
    void api.caseDetail(active, caseId).then((value) => { if (!cancelled) { setDetail(value); setStatus('idle'); } }).catch((error) => { if (!cancelled) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o caso.'); } });
    return () => { cancelled = true; };
  }, [active?.id, caseId, connected, api]);
  useEffect(() => { let cancelled = false; setTimeline([]); if (!active || !connected || !caseId) return () => { cancelled = true; }; setTimelineStatus('loading'); void api.auditPage(active, { limit: 50, objectType: 'case' }).then((page) => { if (!cancelled) { setTimeline(page.items.filter((item) => item.objectId === caseId)); setTimelineStatus('idle'); } }).catch(() => { if (!cancelled) setTimelineStatus('error'); }); return () => { cancelled = true; }; }, [active?.id, caseId, connected, api]);

  async function transition(nextStatus: string) {
    if (!active || !selected || !canOperate) return;
    if (nextStatus === 'completed' && !selected.verified) { setMessage('O caso só pode ser concluído após verificação humana aprovada persistida.'); return; }
    setStatus('saving'); setMessage('Validando transição no servidor…');
    try { const updated = await api.transitionCase(active, selected.id, nextStatus, selected.version, nextStatus === 'completed' && selected.verified); setDetail(updated); setStatus('idle'); setMessage(`Caso atualizado para ${labels[updated.status] ?? updated.status}.`); onReload(); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError && error.status === 409 ? 'O caso mudou no servidor. Atualize para consultar a versão mais recente.' : error instanceof ApiError ? error.message : 'Não foi possível atualizar o caso.'); }
  }

  return <section className="panel" aria-busy={status === 'loading' || status === 'saving' || timelineStatus === 'loading'}><div className="panel-heading"><div><h2>Ciclo de vida dos casos</h2><p className="muted">Transições usam a versão persistida e não alteram a Amazon.</p></div><button className="button button-subtle" onClick={onReload} disabled={!connected || status === 'saving'}>Atualizar</button></div>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar casos.</StateView> : cases.length === 0 ? <StateView state="empty">Nenhum caso persistido neste contexto.</StateView> : <><label>Caso<select value={caseId} onChange={(event) => setCaseId(event.target.value)} disabled={status === 'saving'}>{cases.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>{status === 'loading' && <StateView state="loading">Consultando versão atual…</StateView>}{status === 'error' && <StateView state="error" onRetry={() => { if (active && caseId) { setStatus('loading'); void api.caseDetail(active, caseId).then((value) => { setDetail(value); setStatus('idle'); setMessage(''); }).catch((error) => { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o caso.'); }); } }}>{message}</StateView>}{selected && status !== 'loading' && <div className="case-detail"><div className="panel-heading"><div><h3>{selected.title}</h3><p className="muted">Versão {selected.version} · {labels[selected.status] ?? selected.status}{selected.verified ? ' · verificado' : ''}</p></div><span className={`status-chip ${selected.verified ? 'status-ready' : 'status-stale'}`}>{selected.verified ? 'Evidência aprovada' : 'Verificação pendente'}</span></div>{selected.report && <p><strong>Relato:</strong> {selected.report}</p>}{selected.hypothesis && <p><strong>Hipótese:</strong> {selected.hypothesis}</p>}<div className="button-row">{(transitions[selected.status] ?? []).map((nextStatus) => <button key={nextStatus} className={nextStatus === 'completed' ? 'button button-primary' : 'button button-subtle'} disabled={!canOperate || status === 'saving'} onClick={() => void transition(nextStatus)}>{labels[nextStatus] ?? nextStatus}</button>)}</div><div className="case-timeline"><h3>Timeline auditada</h3>{timelineStatus === 'error' ? <p className="muted">Timeline indisponível; o detalhe do caso continua consultável.</p> : timelineStatus === 'loading' ? <StateView state="loading">Consultando eventos do caso…</StateView> : timeline.length === 0 ? <StateView state="empty">Nenhum evento de auditoria retornado para este caso.</StateView> : <ol className="audit-timeline">{timeline.map((event) => <li key={event.id}><strong>{event.action}</strong><span>{event.result} · {event.occurredAt ?? 'data não informada'}</span><small>{event.actorId ?? 'ator não informado'}</small></li>)}</ol>}</div></div>}</>}{message && status !== 'error' && <p className="connection-notice" role="status">{message}</p>}{!canOperate && connected && cases.length > 0 && <p className="muted">Somente operador/admin pode solicitar transições; o servidor revalida a permissão.</p>}</section>;
}
