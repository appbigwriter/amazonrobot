import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ApiExecution, PublicationAttempt } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext, ProposalRevision } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { executionNeedsReadback, executionStatusClass, filterExecutions } from '../../ui/execution';

const labels: Record<string, string> = { prepared: 'Preparada', sent_assisted: 'Enviada em modo assistido', confirmed: 'Confirmada', partial: 'Parcial', unknown: 'Desconhecida', failed: 'Falhou' };

export function ExecutionPanel({ active, proposal, api, connected, onReload }: { active: OperationContext | null; proposal: ProposalRevision | null; api: ApiClient; connected: boolean; onReload: () => void }) {
  const [items, setItems] = useState<ApiExecution[]>([]);
  const [inFlightItems, setInFlightItems] = useState<ApiExecution[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [historyStale, setHistoryStale] = useState(false);
  const [reconcileBlocked, setReconcileBlocked] = useState(false);
  const [selectedId, setSelectedId] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [outcome, setOutcome] = useState<'confirmed' | 'partial' | 'unknown' | 'failed'>('unknown');
  const [externalReference, setExternalReference] = useState('');
  const [compensationPayload, setCompensationPayload] = useState('{\n  "title": ""\n}');
  const [exportState, setExportState] = useState<'idle' | 'loading' | 'error'>('idle');
  const [pubItems, setPubItems] = useState<PublicationAttempt[]>([]);
  const [pubBusy, setPubBusy] = useState(false);
  const [pubOutcome, setPubOutcome] = useState<'confirmed' | 'partial' | 'unknown' | 'failed'>('unknown');
  const [pubExtRef, setPubExtRef] = useState('');
  const [pubExecuteExternal, setPubExecuteExternal] = useState(false);
  const [pubAuthorizationRef, setPubAuthorizationRef] = useState('');
  const requestRef = useRef<{ prepare?: { key: string; id: string }; send?: { key: string; id: string } }>({});
  const exportKeyRef = useRef<string | undefined>(undefined);
  const loadRequestRef = useRef(0);
  const exportRequestRef = useRef(0);
  const scopeKey = active ? contextKey(active) : '';
  const current = items.find((item) => item.id === selectedId) ?? items[items.length - 1];
  const visibleItems = filterExecutions(items, statusFilter);
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));
  function invalidateExport() { exportRequestRef.current += 1; exportKeyRef.current = undefined; }

  async function reloadHistory() {
    invalidateExport();
    const requestId = ++loadRequestRef.current;
    if (!active || !proposal || !connected) return;
    setStatus('loading'); setMessage('');
    try { const [value, pubs, inFlight] = await Promise.all([api.executions(active, proposal.proposalId), api.publications(active, proposal.proposalId).catch(() => []), api.inFlightExecutions(active, proposal.proposalId).catch(() => [])]); if (requestId !== loadRequestRef.current) return; setItems(value); setPubItems(pubs); setInFlightItems(inFlight); setSelectedId(value.find((item) => item.id === selectedId)?.id ?? value[value.length - 1]?.id ?? ''); setStatus('idle'); setHistoryStale(false); setReconcileBlocked(false); setMessage(''); }
    catch (error) { if (requestId !== loadRequestRef.current) return; if (items.length > 0) { setStatus('idle'); setHistoryStale(true); setMessage(error instanceof ApiError ? `A leitura mais recente falhou: ${error.message}. O histórico exibido pode estar desatualizado.` : 'A leitura mais recente falhou. O histórico exibido pode estar desatualizado.'); } else { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar execuções.'); } }
  }
  useEffect(() => { loadRequestRef.current += 1; exportRequestRef.current += 1; exportKeyRef.current = undefined; setItems([]); setInFlightItems([]); setPubItems([]); setSelectedId(''); setStatusFilter('all'); setMessage(''); setStatus('idle'); setHistoryStale(false); setReconcileBlocked(false); requestRef.current = {}; void reloadHistory(); }, [scopeKey, connected, proposal?.proposalId, api]);

  async function prepare() {
    if (!active || !proposal || !canOperate || proposal.status !== 'approved') return;
    const requestId = loadRequestRef.current;
    const key = `${active.id}\0${proposal.proposalId}\0${proposal.revision}\0prepare`;
    if (!requestRef.current.prepare || requestRef.current.prepare.key !== key) requestRef.current.prepare = { key, id: crypto.randomUUID() };
    setStatus('saving'); setMessage('Preparando execução assistida…');
    try { const execution = await api.prepareExecution(active, proposal.proposalId, proposal.revision, proposal.after, requestRef.current.prepare.id, 'assisted'); if (requestId !== loadRequestRef.current) return; invalidateExport(); setItems((currentItems) => [...currentItems.filter((item) => item.id !== execution.id), execution]); setSelectedId(execution.id); requestRef.current.prepare = undefined; setStatus('idle'); setHistoryStale(false); setMessage('Execução preparada; nenhuma chamada Amazon foi feita.'); }
    catch (error) { if (requestId !== loadRequestRef.current) return; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar a execução.'); }
  }
  async function send() {
    if (!active || !current || !canOperate || current.status !== 'prepared') return;
    const requestId = loadRequestRef.current;
    const key = `${active.id}\0${current.id}\0send`;
    if (!requestRef.current.send || requestRef.current.send.key !== key) requestRef.current.send = { key, id: crypto.randomUUID() };
    setStatus('saving'); setMessage('Enviando em modo assistido…');
    try { const execution = await api.sendExecution(active, current.id, current.version, requestRef.current.send.id); if (requestId !== loadRequestRef.current) return; invalidateExport(); setItems((currentItems) => [...currentItems.filter((item) => item.id !== execution.id), execution]); setSelectedId(execution.id); requestRef.current.send = undefined; setStatus('idle'); setHistoryStale(false); setMessage('Envio assistido registrado; reconciliação ainda é necessária.'); onReload(); }
    catch (error) { if (requestId !== loadRequestRef.current) return; if (error instanceof ApiError && error.retryable) { setStatus('idle'); setHistoryStale(true); setMessage('O resultado do envio é desconhecido. Atualize o status antes de decidir; uma nova tentativa reutiliza a mesma chave idempotente.'); } else { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível enviar a execução.'); } }
  }
  async function reconcile() {
    if (!active || !current || !canOperate || reconcileBlocked || !['sent_assisted', 'unknown', 'partial'].includes(current.status)) return;
    const requestId = loadRequestRef.current;
    setStatus('saving'); setMessage('Registrando reconciliação…');
    try { const execution = await api.reconcileExecution(active, current.id, current.version, outcome, externalReference.trim() || undefined, { source: 'operator_ui' }); if (requestId !== loadRequestRef.current) return; invalidateExport(); setItems((currentItems) => [...currentItems.filter((item) => item.id !== execution.id), execution]); setSelectedId(execution.id); setStatus('idle'); setHistoryStale(false); setReconcileBlocked(false); setMessage('Reconciliação registrada; o resultado permanece no histórico.'); onReload(); }
    catch (error) { if (requestId !== loadRequestRef.current) return; if (error instanceof ApiError && error.retryable) { setStatus('idle'); setHistoryStale(true); setReconcileBlocked(true); setMessage('A reconciliação não foi confirmada. Atualize o status antes de tentar novamente; nenhuma conclusão foi presumida.'); } else { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível reconciliar a execução.'); } }
  }
  async function prepareCompensation() {
    if (!active || !current || !canOperate || !['confirmed', 'partial', 'unknown'].includes(current.status)) return;
    let desiredAfter: Record<string, unknown>;
    try {
      const parsed = JSON.parse(compensationPayload);
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) throw new Error('object');
      desiredAfter = parsed as Record<string, unknown>;
    } catch { setMessage('Informe o estado posterior da compensação como JSON válido.'); return; }
    setStatus('saving'); setMessage('Preparando proposta compensatória…');
    try { const result = await api.prepareCompensation(active, current.id, desiredAfter); setStatus('idle'); setMessage(`Proposta compensatória ${String(result.proposal && typeof result.proposal === 'object' ? (result.proposal as Record<string, unknown>).id ?? 'criada' : 'criada')} criada como rascunho; aprovação humana obrigatória.`); onReload(); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar a compensação.'); }
  }
  async function exportHistory() {
    if (!active || !connected || !items.length) return;
    const requestId = ++exportRequestRef.current;
    if (!exportKeyRef.current) exportKeyRef.current = crypto.randomUUID();
    setExportState('loading'); setMessage('Preparando snapshot autorizado…');
    try {
      const created = await api.createExecutionExport(active, 900, exportKeyRef.current!);
      const metadata = await api.getExecutionExportMetadata(active, created.id);
      const expiresAt = metadata.expiresAt ? Date.parse(metadata.expiresAt) : NaN;
      if (metadata.id !== created.id || metadata.checksum !== created.checksum) throw new ApiError('Os metadados do snapshot não conferem; nada foi baixado.', 409, 'export_checksum_mismatch');
      if (metadata.expiresAt && (!Number.isFinite(expiresAt) || expiresAt <= Date.now())) throw new ApiError('O snapshot autorizado expirou antes do download; gere uma nova exportação.', 410, 'export_expired');
      const exported = await api.getExecutionExport(active, created.id);
      if (requestId !== exportRequestRef.current) return;
      const blob = new Blob([JSON.stringify(exported.payload, null, 2)], { type: 'application/json;charset=utf-8' });
      if (typeof URL.createObjectURL !== 'function') throw new Error('download_unavailable');
      const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = `team-amazon-executions-${created.id}.json`; anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 0);
      setExportState('idle'); setMessage(`Snapshot ${created.id} validado (${metadata.itemCount} item(ns), cobertura ${metadata.coverage}); expira em ${metadata.expiresAt ?? 'prazo não informado'}.`);
    } catch (error) { if (requestId !== exportRequestRef.current) return; setExportState('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar o snapshot de execução.'); }
  }

  const pubCurrent = pubItems[pubItems.length - 1] ?? null;
  async function preparePublication() {
    if (!active || !proposal || !canOperate || proposal.status !== 'approved') return;
    setPubBusy(true); setMessage('Preparando publicação assistida…');
    try {
      const attempt = await api.preparePublication(active, proposal.proposalId, proposal.revision, proposal.after);
      setPubItems((c) => [...c.filter((i) => i.id !== attempt.id), attempt]);
      setMessage('Publicação assistida preparada; nenhuma mutação na SP-API foi enviada.');
    } catch (error) { setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar publicação assistida.'); }
    finally { setPubBusy(false); }
  }
  async function sendPublication() {
    if (!active || !pubCurrent || !canOperate) return;
    if (pubExecuteExternal && (!active || active.permission !== 'admin' || !pubAuthorizationRef.trim())) {
      setMessage('Escrita externa exige perfil admin e referência de aprovação.');
      return;
    }
    setPubBusy(true); setMessage('Registrando envio assistido de publicação…');
    try {
      const attempt = await api.sendPublication(active, pubCurrent.id, pubCurrent.version, crypto.randomUUID(), { executeExternal: pubExecuteExternal, authorizedReference: pubAuthorizationRef });
      setPubItems((c) => c.map((i) => i.id === attempt.id ? attempt : i));
      setMessage('Envio assistido de publicação registrado; aguardando reconciliação.');
      onReload();
    } catch (error) { setMessage(error instanceof ApiError ? error.message : 'Não foi possível enviar publicação assistida.'); }
    finally { setPubBusy(false); }
  }
  async function reconcilePublication() {
    if (!active || !pubCurrent || !canOperate) return;
    setPubBusy(true); setMessage('Reconciliando publicação assistida…');
    try {
      const attempt = await api.reconcilePublication(active, pubCurrent.id, pubCurrent.version, pubOutcome, pubExtRef.trim() || undefined, { source: 'operator_ui' });
      setPubItems((c) => c.map((i) => i.id === attempt.id ? attempt : i));
      setMessage(`Publicação reconciliada: ${attempt.status}.`);
      onReload();
    } catch (error) { setMessage(error instanceof ApiError ? error.message : 'Não foi possível reconciliar publicação.'); }
    finally { setPubBusy(false); }
  }

  if (!proposal) return <section className="panel"><h2>Execução assistida</h2><StateView state="empty">Selecione uma proposta aprovada para consultar execuções.</StateView></section>;
  const currentStatusClass = executionStatusClass(current?.status, historyStale);
  return <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
    <div className="panel-heading"><div><h2>Execução assistida</h2><p className="muted">{proposal.proposalId} · revisão {proposal.revision}. Preparar/enviar não publica automaticamente na Amazon.</p></div><div className="button-row"><span className={`status-chip ${currentStatusClass}`}>{current ? labels[current.status] ?? current.status : 'Sem execução'}</span>{inFlightItems.length > 0 && <span className="status-chip status-stale" title="Ações enviadas que ainda exigem leitura e reconciliação">{inFlightItems.length} em voo</span>}<button className="button button-subtle" onClick={() => void reloadHistory()} disabled={!connected || status === 'loading' || status === 'saving'}>{status === 'loading' ? 'Atualizando…' : 'Atualizar status'}</button></div></div>
    {status === 'loading' && <StateView state="loading">Consultando execuções persistidas…</StateView>}
    {status === 'error' && <StateView state="error" onRetry={() => void reloadHistory()}>{message}</StateView>}
    {historyStale && status !== 'error' && <StateView state="stale" onRetry={() => void reloadHistory()}>A leitura exibida pode estar desatualizada. Confirme o status no servidor antes de repetir uma ação.</StateView>}
    {status !== 'loading' && status !== 'error' && items.length > 0 && <div className="execution-history"><div className="filter-row"><label>Filtrar status<select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="all">Todos</option>{Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><span className="muted">{visibleItems.length} de {items.length} registro(s)</span><button className="button button-subtle" onClick={() => void exportHistory()} disabled={exportState === 'loading' || !connected}>{exportState === 'loading' ? 'Preparando snapshot…' : 'Exportar execuções'}</button></div><ol>{visibleItems.map((item) => <li key={item.id}><button className="link-button" aria-current={current?.id === item.id ? 'true' : undefined} onClick={() => setSelectedId(item.id)}><strong>{labels[item.status] ?? item.status}</strong><span>v{item.version} · {item.createdAt ?? 'data não informada'}</span></button></li>)}</ol></div>}
    {status !== 'loading' && status !== 'error' && !current && <><StateView state="empty">Nenhuma execução preparada para esta proposta.</StateView><button className="button button-primary" onClick={() => void prepare()} disabled={!canOperate || proposal.status !== 'approved' || status === 'saving'}>Preparar execução assistida</button></>}
    {current && <div className="execution-detail"><p><strong>Status:</strong> {labels[current.status] ?? current.status} · versão {current.version} · modo {current.mode}</p><p className="muted">Payload hash: {current.payloadHash} · criada em {current.createdAt ?? 'data não informada'}</p>{current.sentAt && <p className="muted">Enviada em: {current.sentAt} · confirmada em: {current.confirmedAt ?? 'ainda não confirmada'}</p>}{current.externalReference && <p className="muted">Referência externa: {current.externalReference}</p>}{['unknown', 'partial'].includes(current.status) && <div className="state state-stale" role="status">Resultado inconclusivo: consulte o sistema externo e reconcilie com evidência operacional. Isso não confirma publicação.</div>}{current.status === 'failed' && <div className="state state-error" role="status">A execução foi registrada como falha; nenhuma nova tentativa é automática.</div>}{current.status === 'confirmed' && <div className="state state-pending" role="status">Confirmação registrada no serviço; a UI não declara sucesso além do retorno persistido.</div>}{Object.keys(current.verification).length > 0 && <pre className="dossier-json">{JSON.stringify(current.verification, null, 2)}</pre>}<div className="button-row">{current.status === 'prepared' && <button className="button button-primary" onClick={() => void send()} disabled={!canOperate || status === 'saving'}>{status === 'saving' ? 'Enviando…' : requestRef.current.send ? 'Tentar envio novamente' : 'Enviar assistido'}</button>}{executionNeedsReadback(current.status) && <><label>Resultado<select value={outcome} onChange={(event) => setOutcome(event.target.value as typeof outcome)} disabled={!canOperate || status === 'saving' || reconcileBlocked}><option value="unknown">Desconhecido</option><option value="confirmed">Confirmado</option><option value="partial">Parcial</option><option value="failed">Falhou</option></select></label><label>Referência externa (opcional)<input value={externalReference} onChange={(event) => setExternalReference(event.target.value)} disabled={!canOperate || status === 'saving' || reconcileBlocked} /></label><button className="button button-subtle" onClick={() => void reconcile()} disabled={!canOperate || status === 'saving' || reconcileBlocked}>{reconcileBlocked ? 'Atualize antes de reconciliar' : 'Reconciliar'}</button></>}</div>{['confirmed', 'partial', 'unknown'].includes(current.status) && <div className="state state-pending"><p><strong>Preparar compensação</strong>: gera uma nova proposta revisável; não desfaz efeitos externos automaticamente.</p><textarea aria-label="Estado posterior da compensação em JSON" value={compensationPayload} onChange={(event) => setCompensationPayload(event.target.value)} disabled={!canOperate || status === 'saving'} rows={4} /><button className="button button-subtle" onClick={() => void prepareCompensation()} disabled={!canOperate || status === 'saving'}>Criar proposta compensatória</button></div>}</div>}
    <div className="panel" style={{ marginTop: 16 }}>
      <div className="panel-heading"><div><h3>Publicação assistida</h3><p className="muted">Ciclo dedicado de preparo, envio assistido e reconciliação de publicação de listing sem escrita automática na Amazon.</p></div><span className="status-chip status-empty">{pubCurrent ? pubCurrent.status : 'Nenhuma tentativa'}</span></div>
      <div className="button-row">
        {!pubCurrent && <button type="button" className="button button-primary" disabled={!canOperate || proposal.status !== 'approved' || pubBusy} onClick={() => void preparePublication()}>Preparar publicação assistida</button>}
        {pubCurrent && pubCurrent.status === 'prepared' && <><label className="inline-check"><input type="checkbox" checked={pubExecuteExternal} onChange={(event) => setPubExecuteExternal(event.target.checked)} disabled={!canOperate || pubBusy || active?.permission !== 'admin'} /> Enviar para a Amazon agora</label>{pubExecuteExternal && <label>Referência de aprovação<input value={pubAuthorizationRef} onChange={(event) => setPubAuthorizationRef(event.target.value)} placeholder="ID da aprovação" required /></label>}<button type="button" className="button button-primary" disabled={!canOperate || pubBusy || (pubExecuteExternal && active?.permission !== 'admin')} onClick={() => void sendPublication()}>{pubExecuteExternal ? 'Enviar à Amazon' : 'Enviar publicação assistida'}</button></>}
        {pubCurrent && ['sent_assisted', 'unknown', 'partial'].includes(pubCurrent.status) && <>
          <label>Retorno publicação<select value={pubOutcome} onChange={(e) => setPubOutcome(e.target.value as typeof pubOutcome)}><option value="unknown">Desconhecido</option><option value="confirmed">Confirmado</option><option value="partial">Parcial</option><option value="failed">Falhou</option></select></label>
          <label>Ref externa<input value={pubExtRef} onChange={(e) => setPubExtRef(e.target.value)} /></label>
          <button type="button" className="button button-subtle" disabled={!canOperate || pubBusy} onClick={() => void reconcilePublication()}>Reconciliar publicação</button>
        </>}
      </div>
    </div>
    {message && <p className="connection-notice" role={status === 'error' ? 'alert' : 'status'}>{message}</p>}{!canOperate && connected && <p className="muted">Somente operador/admin pode preparar, enviar ou reconciliar; o servidor revalida a permissão.</p>}
  </section>;
}
