import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { AgentJob, UsagePage } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function UsagePanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [page, setPage] = useState<UsagePage | null>(null);
  const [jobs, setJobs] = useState<AgentJob[]>([]);
  const [specialty, setSpecialty] = useState('catalog');
  const [jobObjective, setJobObjective] = useState('Auditar atributos pendentes do catálogo');
  const [jobBusy, setJobBusy] = useState(false);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error' | 'stale' | 'forbidden'>('idle');
  const [message, setMessage] = useState('');
  const [taskId, setTaskId] = useState('');
  const [period, setPeriod] = useState('');
  const requestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : '';
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));

  async function load(filter?: { taskId?: string; period?: string }) {
    if (!active || !connected) return;
    const requestId = ++requestRef.current;
    const requestedTaskId = filter?.taskId ?? taskId;
    const requestedPeriod = filter?.period ?? period;
    setStatus('loading'); setMessage('');
    try {
      const [next, nextJobs] = await Promise.all([
        api.usage(active, { taskId: requestedTaskId.trim() || undefined, period: requestedPeriod.trim() || undefined, limit: 100 }),
        api.agentJobs(active).catch(() => []),
      ]);
      if (requestId !== requestRef.current) return;
      setPage(next); setJobs(nextJobs); setStatus('idle');
    } catch (error) {
      if (requestId !== requestRef.current) return;
      const apiError = error instanceof ApiError ? error : null;
      setStatus(apiError?.status === 403 ? 'forbidden' : page ? 'stale' : 'error');
      setMessage(apiError?.message ?? 'Não foi possível consultar o consumo atribuído.');
    }
  }
  async function enqueueJob(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canOperate || !jobObjective.trim()) return;
    setJobBusy(true); setMessage('Enfileirando job de agente…');
    try {
      const created = await api.enqueueAgentJob(active, { specialty, payload: { objective: jobObjective.trim() } });
      setJobs((c) => [created, ...c]);
      setMessage(`Job ${created.specialty} enfileirado.`);
    } catch (error) { setMessage(error instanceof ApiError ? error.message : 'Não foi possível enfileirar job.'); }
    finally { setJobBusy(false); }
  }
  async function executeJob(job: AgentJob) {
    if (!active || !canOperate) return;
    setJobBusy(true); setMessage(`Executando job ${job.specialty} com ToolGateway e ledger de uso…`);
    try {
      const updated = await api.runAgentJob(active, job.id, job.version);
      await load();
      setMessage(`Job finalizado com status ${updated.status}; evento de uso registrado.`);
    } catch (error) { setMessage(error instanceof ApiError ? error.message : 'Falha ao executar job persistido.'); }
    finally { setJobBusy(false); }
  }
  async function cancelJob(job: AgentJob) {
    if (!active || !canOperate) return;
    setJobBusy(true);
    try {
      await api.cancelAgentJob(active, job.id, job.version);
      await load();
      setMessage('Job cancelado.');
    } catch (error) { setMessage(error instanceof ApiError ? error.message : 'Falha ao cancelar job.'); }
    finally { setJobBusy(false); }
  }
  useEffect(() => { requestRef.current += 1; setPage(null); setStatus('idle'); setMessage(''); setTaskId(''); setPeriod(''); if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; void load({ taskId: '', period: '' }); }, [scopeKey, connected]);
  const summary = page?.summary;

  return <section className="panel" aria-busy={status === 'loading'}><div className="panel-heading"><div><h2>Permissões e consumo de IA</h2><p className="muted">Leitura do uso atribuído a tarefas/agentes neste contexto. O servidor separa custo de IA de Ads.</p></div><button className="button button-subtle" onClick={() => void load()} disabled={!connected || status === 'loading'}>{status === 'loading' ? 'Consultando…' : 'Atualizar consumo'}</button></div>{!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar consumo.</StateView></div> : status === 'forbidden' ? <StateView state="forbidden">O servidor não autorizou consultar o consumo neste contexto.</StateView> : status === 'error' ? <StateView state="error" onRetry={() => void load()}>{message}</StateView> : <><form className="filter-row" onSubmit={(event) => { event.preventDefault(); void load(); }}><label htmlFor="usage-task">Tarefa (opcional)<input id="usage-task" value={taskId} onChange={(event) => setTaskId(event.target.value)} placeholder="ID persistido" /></label><label htmlFor="usage-period">Período (opcional)<input id="usage-period" value={period} onChange={(event) => setPeriod(event.target.value)} placeholder="período retornado pelo servidor" /></label><button className="button button-subtle" disabled={status === 'loading'}>Filtrar</button></form>{status === 'loading' && !page && <StateView state="loading">Consultando uso atribuído…</StateView>}{status === 'stale' && <StateView state="stale"><span>{message || 'O consumo exibido pode estar desatualizado.'}</span><button className="button button-subtle" onClick={() => void load()}>Atualizar leitura</button></StateView>}{summary && <div className="cards-grid"><article className="metric-card"><span>Unidades</span><strong>{summary.units}</strong><small>domínio {summary.costDomain}</small></article><article className="metric-card"><span>Custo total</span><strong>{summary.costAvailable && summary.totalCost !== null ? `${summary.totalCost} ${summary.currency ?? ''}` : 'Indisponível'}</strong><small>{summary.missingCostCount ? `${summary.missingCostCount} item(ns) sem custo` : `estado ${summary.costStatus}`}</small></article><article className="metric-card"><span>Escopo</span><strong>{String(page.permissions.scope ? 'Autorizado' : 'Retornado')}</strong><small>{summary.adsExcluded ? 'Ads excluído deste resumo' : 'Domínio não informado'}</small></article></div>}{summary && !summary.costAvailable && <StateView state="stale">Custo não mensurável neste recorte; isso não significa custo zero ou gratuidade.</StateView>}{page && page.items.length === 0 ? <StateView state="empty">Nenhum uso atribuído neste contexto e filtro.</StateView> : page && <div className="table-scroll"><table><caption className="sr-only">Uso atribuído por tarefa e agente</caption><thead><tr><th>Tarefa</th><th>Agente</th><th>Unidades</th><th>Custo</th><th>Período</th></tr></thead><tbody>{page.items.map((item) => <tr key={item.id}><td>{item.taskId ?? 'não informado'}</td><td>{item.agentId ?? 'não informado'}</td><td>{item.units}</td><td>{item.costAvailable && item.cost !== null ? `${item.cost} ${item.currency ?? ''}` : 'Indisponível'}</td><td>{item.period ?? 'não informado'}</td></tr>)}</tbody></table></div>}{page && <p className="muted">Mutação externa: {page.externalMutation ? 'reportada pelo servidor' : 'não executada'} · escopo de leitura revalidado pelo servidor.</p>}
  <div className="panel stack" style={{ marginTop: 16 }}>
    <div className="panel-heading"><div><h3>Fila persistente de agentes</h3><p className="muted">Executa especialistas locais respeitando barreira de pausa e grava consumo automático em <code>usage_events</code>.</p></div></div>
    {canOperate && <form className="two-column" onSubmit={(e) => void enqueueJob(e)}><label>Especialidade<select value={specialty} onChange={(e) => setSpecialty(e.target.value)} disabled={jobBusy}><option value="catalog">Catálogo</option><option value="content">Conteúdo</option><option value="market">Mercado e descoberta</option><option value="custom">Personalização (Custom)</option><option value="logistics">Logística e oferta</option><option value="finance">Finanças e margem</option><option value="ads">Ads e tráfego</option><option value="health">Saúde da conta</option><option value="programs">Programas e suporte</option><option value="intelligence">Inteligência competitiva</option><option value="experiments">Experimentos</option><option value="rules">Regras e políticas</option></select></label><label>Objetivo do job<input value={jobObjective} onChange={(e) => setJobObjective(e.target.value)} required disabled={jobBusy} /></label><button className="button button-primary" disabled={jobBusy}>Enfileirar job de agente</button></form>}
    {jobs.length === 0 ? <p className="muted">Nenhum job de agente enfileirado neste contexto.</p> : <ul className="queue-list">{jobs.map((job) => <li key={job.id}><span><strong>{job.specialty}@{job.agentVersion}</strong> · {job.status} · v{job.version}<br /><span className="muted">Passos: {job.steps} · custo: {job.costStatus}{job.usageEventId ? ` · uso ${job.usageEventId}` : ''}</span></span><span className="button-row">{canOperate && ['queued', 'paused'].includes(job.status) && <button type="button" className="button button-primary" disabled={jobBusy} onClick={() => void executeJob(job)}>Executar job</button>}{canOperate && !['completed', 'cancelled'].includes(job.status) && <button type="button" className="button button-subtle" disabled={jobBusy} onClick={() => void cancelJob(job)}>Cancelar</button>}</span></li>)}</ul>}
  </div>
  {message && <p className="connection-notice" role="status">{message}</p>}
  </>}</section>;
}
