import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ApiExecution, ApprovalDecision } from '../../ui/api';
import type { OperationContext, ProposalRevision } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { approvalDecisionClass, approvalDecisionLabel } from '../../ui/approval';

export function ApprovalHistoryPanel({ active, proposal, api, connected, onReload, refreshToken }: { active: OperationContext | null; proposal: ProposalRevision | null; api: ApiClient; connected: boolean; onReload: () => void; refreshToken?: string | null }) {
  const [items, setItems] = useState<ApprovalDecision[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [reason, setReason] = useState('');
  const [checkBusy, setCheckBusy] = useState(false);
  const [checkMessage, setCheckMessage] = useState('');
  const [linkedExecutions, setLinkedExecutions] = useState<ApiExecution[]>([]);
  const requestRef = useRef<{ key: string; id: string } | null>(null);
  const actionRequestRef = useRef(0);
  const historyRequestRef = useRef(0);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const historyRef = useRef<HTMLOListElement | null>(null);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const latest = items[items.length - 1];
  const scopeKey = active ? contextKey(active) : '';
  const canRevoke = Boolean(connected && active && (active.permission === 'approve' || active.permission === 'admin') && latest?.decision === 'approved' && proposal?.revision === latest.revision);
  useEffect(() => { if (status === 'error' || checkMessage || (status === 'idle' && items.length === 0 && proposal)) messageRef.current?.focus(); else if (status === 'idle' && items.length > 0) historyRef.current?.focus(); }, [status, checkMessage, items, proposal]);

  useEffect(() => {
    const requestId = ++historyRequestRef.current;
    let cancelled = false;
    actionRequestRef.current += 1; setItems([]); setLinkedExecutions([]); setMessage(''); setReason(''); setStatus('idle'); requestRef.current = null;
    setCheckMessage(''); setCheckBusy(false);
    if (!active || !proposal || !connected) return () => { cancelled = true; };
    setStatus('loading');
    void Promise.all([
      api.proposalApprovals(active, proposal.proposalId),
      api.executions(active, proposal.proposalId).catch(() => []),
    ]).then(([value, execs]) => { if (!cancelled && requestId === historyRequestRef.current) { setItems(value); setLinkedExecutions(execs); setStatus('idle'); } }).catch((error) => { if (!cancelled && requestId === historyRequestRef.current) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o histórico da decisão.'); } });
    return () => { cancelled = true; };
  }, [scopeKey, connected, proposal?.proposalId, proposal?.revision, proposal?.status, refreshToken, api]);
  useEffect(() => { if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [connected]);

  async function retryHistory() {
    if (!active || !proposal || !connected) return;
    const requestId = ++historyRequestRef.current;
    setStatus('loading'); setMessage('');
    try { const value = await api.proposalApprovals(active, proposal.proposalId); if (requestId !== historyRequestRef.current) return; setItems(value); setStatus('idle'); }
    catch (error) { if (requestId !== historyRequestRef.current) return; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o histórico da decisão.'); }
  }

  async function revoke() {
    if (!active || !proposal || !canRevoke || reason.trim().length < 10) return;
    const actionId = ++actionRequestRef.current;
    const key = `${scopeKey}\0${proposal.proposalId}\0${proposal.revision}\0${reason.trim()}`;
    if (!requestRef.current || requestRef.current.key !== key) requestRef.current = { key, id: crypto.randomUUID() };
    setStatus('saving'); setMessage('Registrando revogação…');
    try { const decision = await api.revokeProposal(active, proposal.proposalId, proposal.revision, reason.trim(), requestRef.current.id); if (actionId !== actionRequestRef.current) return; setItems((current) => [...current, decision]); requestRef.current = null; setReason(''); setStatus('idle'); setMessage('Revogação registrada pelo servidor; nenhuma publicação externa foi feita.'); onReload(); }
    catch (error) { if (actionId !== actionRequestRef.current) return; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível registrar a revogação.'); }
  }

  async function checkDispatch() {
    if (!active || !proposal || latest?.decision !== 'approved' || latest.revision !== proposal.revision) return;
    const actionId = ++actionRequestRef.current;
    setCheckBusy(true); setCheckMessage('Revalidando a autorização da revisão…');
    try { const result = await api.checkProposalDispatch(active, proposal.proposalId, proposal.revision, proposal.after); if (actionId !== actionRequestRef.current) return; setCheckMessage(result.status === 'allowed' && !result.externalExecution ? 'A revisão continua autorizada para despacho; nenhuma ação externa foi executada.' : 'A revisão não está autorizada para despacho.'); }
    catch (error) { if (actionId !== actionRequestRef.current) return; setCheckMessage(error instanceof ApiError ? `Autorização não confirmada: ${error.message}` : 'Autorização não confirmada.'); }
    finally { if (actionId === actionRequestRef.current) setCheckBusy(false); }
  }

  const sentExecution = linkedExecutions.find((e) => ['sent_assisted', 'confirmed', 'partial', 'unknown'].includes(e.status)) ?? null;
  if (!proposal) return <section className="panel"><h2>Histórico de decisão</h2><StateView state="empty">Selecione uma proposta para consultar decisões persistidas.</StateView></section>;
  if (!connected) return <section className="panel"><div className="panel-heading"><div><h2>Histórico de decisão</h2><p className="muted">A proposta selecionada permanece local até uma conexão autorizar a leitura.</p></div><span className="status-chip status-empty">Não consultado</span></div><div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar decisões persistidas.</StateView></div></section>;
  return <section className="panel" aria-busy={status === 'loading' || status === 'saving' || checkBusy}><div className="panel-heading"><div><h2>Histórico de decisão</h2><p className="muted">{proposal.proposalId} · revisão {proposal.revision}. O histórico é somente leitura até uma revogação autorizada.</p></div><span className={`status-chip ${latest ? approvalDecisionClass(latest.decision) : 'status-empty'}`}>{latest ? approvalDecisionLabel(latest.decision) : 'Sem decisões'}</span></div>{sentExecution && <StateView state="stale">Ação já enviada ({sentExecution.status}, v{sentExecution.version}): revogar impede apenas novas execuções, sem prometer desfazer ou cancelar efeito externo já enviado.</StateView>}{status === 'loading' && <StateView state="loading">Consultando decisões persistidas…</StateView>}{status === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => void retryHistory()}>{message}</StateView></div>}{status !== 'loading' && status !== 'error' && (items.length ? <ol ref={historyRef} tabIndex={-1} aria-live="polite" className="approval-history">{items.map((item) => <li key={item.id}><strong>{approvalDecisionLabel(item.decision)}</strong><span>revisão {item.revision} · {item.actorId ?? 'ator não informado'} · {item.createdAt ?? 'data não informada'}</span>{item.reason && <p>{item.reason}</p>}</li>)}</ol> : <div ref={messageRef} tabIndex={-1}><StateView state="empty">Nenhuma decisão persistida para esta revisão.</StateView></div>)}{latest?.decision === 'approved' && latest.revision === proposal.revision && <button className="button button-subtle" onClick={() => void checkDispatch()} disabled={checkBusy || status === 'saving'}>{checkBusy ? 'Revalidando…' : 'Revalidar autorização de despacho'}</button>}{checkMessage && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role="status">{checkMessage}</p></div>}{canRevoke && <div className="form-grid"><label>Motivo da revogação (mínimo 10 caracteres)<textarea value={reason} onChange={(event) => setReason(event.target.value)} rows={3} minLength={10} disabled={status === 'saving'} placeholder="Explique por que a aprovação deve ser revogada." /></label><button className="button button-subtle" onClick={() => void revoke()} disabled={status === 'saving' || reason.trim().length < 10}>{status === 'saving' ? 'Revogando…' : 'Revogar aprovação'}</button></div>}{message && status !== 'error' && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role="status">{message}</p></div>}{!canRevoke && latest?.decision === 'approved' && <p className="muted">Revogação exige papel reviewer/admin, a revisão atual e revalidação server-side.</p>}</section>;
}
