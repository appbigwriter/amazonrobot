import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ApiExecution } from '../../ui/api';
import type { OperationContext, ProposalRevision } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { filterExecutions } from '../../ui/execution';

const labels: Record<string, string> = { prepared: 'Preparada', sent_assisted: 'Enviada em modo assistido', confirmed: 'Confirmada', partial: 'Parcial', unknown: 'Desconhecida', failed: 'Falhou' };

export function ExecutionPanel({ active, proposal, api, connected, onReload }: { active: OperationContext | null; proposal: ProposalRevision | null; api: ApiClient; connected: boolean; onReload: () => void }) {
  const [items, setItems] = useState<ApiExecution[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [selectedId, setSelectedId] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [outcome, setOutcome] = useState<'confirmed' | 'partial' | 'unknown' | 'failed'>('unknown');
  const [externalReference, setExternalReference] = useState('');
  const [exportState, setExportState] = useState<'idle' | 'loading' | 'error'>('idle');
  const requestRef = useRef<{ prepare?: { key: string; id: string }; send?: { key: string; id: string } }>({});
  const exportKeyRef = useRef<string | undefined>(undefined);
  const current = items.find((item) => item.id === selectedId) ?? items[items.length - 1];
  const visibleItems = filterExecutions(items, statusFilter);
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));

  async function reloadHistory() {
    if (!active || !proposal || !connected) return;
    setStatus('loading'); setMessage('');
    try { const value = await api.executions(active, proposal.proposalId); setItems(value); setSelectedId(value[value.length - 1]?.id ?? ''); setStatus('idle'); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar execuções.'); }
  }
  useEffect(() => { setItems([]); setSelectedId(''); setStatusFilter('all'); setMessage(''); setStatus('idle'); requestRef.current = {}; void reloadHistory(); }, [active?.id, connected, proposal?.proposalId, api]);

  async function prepare() {
    if (!active || !proposal || !canOperate || proposal.status !== 'approved') return;
    const key = `${active.id}\0${proposal.proposalId}\0${proposal.revision}\0prepare`;
    if (!requestRef.current.prepare || requestRef.current.prepare.key !== key) requestRef.current.prepare = { key, id: crypto.randomUUID() };
    setStatus('saving'); setMessage('Preparando execução assistida…');
    try { const execution = await api.prepareExecution(active, proposal.proposalId, proposal.revision, proposal.after, requestRef.current.prepare.id, 'assisted'); setItems((currentItems) => [...currentItems.filter((item) => item.id !== execution.id), execution]); setSelectedId(execution.id); requestRef.current.prepare = undefined; setStatus('idle'); setMessage('Execução preparada; nenhuma chamada Amazon foi feita.'); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar a execução.'); }
  }
  async function send() {
    if (!active || !current || !canOperate || current.status !== 'prepared') return;
    const key = `${active.id}\0${current.id}\0send`;
    if (!requestRef.current.send || requestRef.current.send.key !== key) requestRef.current.send = { key, id: crypto.randomUUID() };
    setStatus('saving'); setMessage('Enviando em modo assistido…');
    try { const execution = await api.sendExecution(active, current.id, current.version, requestRef.current.send.id); setItems((currentItems) => [...currentItems.filter((item) => item.id !== execution.id), execution]); setSelectedId(execution.id); requestRef.current.send = undefined; setStatus('idle'); setMessage('Envio assistido registrado; reconciliação ainda é necessária.'); onReload(); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível enviar a execução.'); }
  }
  async function reconcile() {
    if (!active || !current || !canOperate || !['sent_assisted', 'unknown', 'partial'].includes(current.status)) return;
    setStatus('saving'); setMessage('Registrando reconciliação…');
    try { const execution = await api.reconcileExecution(active, current.id, current.version, outcome, externalReference.trim() || undefined, { source: 'operator_ui' }); setItems((currentItems) => [...currentItems.filter((item) => item.id !== execution.id), execution]); setSelectedId(execution.id); setStatus('idle'); setMessage('Reconciliação registrada; o resultado permanece no histórico.'); onReload(); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível reconciliar a execução.'); }
  }
  async function exportHistory() {
    if (!active || !connected || !items.length) return;
    if (!exportKeyRef.current) exportKeyRef.current = crypto.randomUUID();
    setExportState('loading'); setMessage('Preparando snapshot autorizado…');
    try { const created = await api.createExecutionExport(active, 900, exportKeyRef.current!); const exported = await api.getExecutionExport(active, created.id); const blob = new Blob([JSON.stringify(exported.payload, null, 2)], { type: 'application/json;charset=utf-8' }); if (typeof URL.createObjectURL !== 'function') throw new Error('download_unavailable'); const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = `team-amazon-executions-${created.id}.json`; anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 0); setExportState('idle'); setMessage(`Snapshot ${created.id} preparado; expira em ${created.expiresAt ?? 'prazo não informado'}.`); }
    catch (error) { setExportState('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar o snapshot de execução.'); }
  }

  if (!proposal) return <section className="panel"><h2>Execução assistida</h2><StateView state="empty">Selecione uma proposta aprovada para consultar execuções.</StateView></section>;
  return <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
    <div className="panel-heading"><div><h2>Execução assistida</h2><p className="muted">{proposal.proposalId} · revisão {proposal.revision}. Preparar/enviar não publica automaticamente na Amazon.</p></div><span className={`status-chip ${current?.status === 'unknown' || current?.status === 'partial' ? 'status-stale' : current ? 'status-pending' : 'status-empty'}`}>{current ? labels[current.status] ?? current.status : 'Sem execução'}</span></div>
    {status === 'loading' && <StateView state="loading">Consultando execuções persistidas…</StateView>}
    {status === 'error' && <StateView state="error" onRetry={() => void reloadHistory()}>{message}</StateView>}
    {status !== 'loading' && status !== 'error' && items.length > 0 && <div className="execution-history"><div className="filter-row"><label>Filtrar status<select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="all">Todos</option>{Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><span className="muted">{visibleItems.length} de {items.length} registro(s)</span><button className="button button-subtle" onClick={() => void exportHistory()} disabled={exportState === 'loading' || !connected}>{exportState === 'loading' ? 'Preparando snapshot…' : 'Exportar execuções'}</button></div><ol>{visibleItems.map((item) => <li key={item.id}><button className="link-button" aria-current={current?.id === item.id ? 'true' : undefined} onClick={() => setSelectedId(item.id)}><strong>{labels[item.status] ?? item.status}</strong><span>v{item.version} · {item.createdAt ?? 'data não informada'}</span></button></li>)}</ol></div>}
    {status !== 'loading' && status !== 'error' && !current && <><StateView state="empty">Nenhuma execução preparada para esta proposta.</StateView><button className="button button-primary" onClick={() => void prepare()} disabled={!canOperate || proposal.status !== 'approved' || status === 'saving'}>Preparar execução assistida</button></>}
    {current && <div className="execution-detail"><p><strong>Status:</strong> {labels[current.status] ?? current.status} · versão {current.version} · modo {current.mode}</p><p className="muted">Payload hash: {current.payloadHash} · criada em {current.createdAt ?? 'data não informada'}</p>{current.sentAt && <p className="muted">Enviada em: {current.sentAt} · confirmada em: {current.confirmedAt ?? 'ainda não confirmada'}</p>}{current.externalReference && <p className="muted">Referência externa: {current.externalReference}</p>}{Object.keys(current.verification).length > 0 && <pre className="dossier-json">{JSON.stringify(current.verification, null, 2)}</pre>}<div className="button-row">{current.status === 'prepared' && <button className="button button-primary" onClick={() => void send()} disabled={!canOperate || status === 'saving'}>{status === 'saving' ? 'Enviando…' : 'Enviar assistido'}</button>}{['sent_assisted', 'unknown', 'partial'].includes(current.status) && <><label>Resultado<select value={outcome} onChange={(event) => setOutcome(event.target.value as typeof outcome)} disabled={!canOperate || status === 'saving'}><option value="unknown">Desconhecido</option><option value="confirmed">Confirmado</option><option value="partial">Parcial</option><option value="failed">Falhou</option></select></label><label>Referência externa (opcional)<input value={externalReference} onChange={(event) => setExternalReference(event.target.value)} disabled={!canOperate || status === 'saving'} /></label><button className="button button-subtle" onClick={() => void reconcile()} disabled={!canOperate || status === 'saving'}>Reconciliar</button></>}</div></div>}
    {message && <p className="connection-notice" role={status === 'error' ? 'alert' : 'status'}>{message}</p>}{!canOperate && connected && <p className="muted">Somente operador/admin pode preparar, enviar ou reconciliar; o servidor revalida a permissão.</p>}
  </section>;
}
