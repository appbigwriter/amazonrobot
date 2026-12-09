import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { UsagePage } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function UsagePanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [page, setPage] = useState<UsagePage | null>(null);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error' | 'stale' | 'forbidden'>('idle');
  const [message, setMessage] = useState('');
  const [taskId, setTaskId] = useState('');
  const [period, setPeriod] = useState('');

  async function load() {
    if (!active || !connected) return;
    setStatus('loading'); setMessage('');
    try { setPage(await api.usage(active, { taskId: taskId.trim() || undefined, period: period.trim() || undefined, limit: 100 })); setStatus('idle'); }
    catch (error) { const apiError = error instanceof ApiError ? error : null; setStatus(apiError?.status === 403 ? 'forbidden' : page ? 'stale' : 'error'); setMessage(apiError?.message ?? 'Não foi possível consultar o consumo atribuído.'); }
  }
  useEffect(() => { setPage(null); setStatus('idle'); setMessage(''); void load(); }, [active?.id, connected]);
  const summary = page?.summary;

  return <section className="panel" aria-busy={status === 'loading'}><div className="panel-heading"><div><h2>Permissões e consumo de IA</h2><p className="muted">Leitura do uso atribuído a tarefas/agentes neste contexto. O servidor separa custo de IA de Ads.</p></div><button className="button button-subtle" onClick={() => void load()} disabled={!connected || status === 'loading'}>{status === 'loading' ? 'Consultando…' : 'Atualizar consumo'}</button></div>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar consumo.</StateView> : status === 'forbidden' ? <StateView state="forbidden">O servidor não autorizou consultar o consumo neste contexto.</StateView> : status === 'error' ? <StateView state="error" onRetry={() => void load()}>{message}</StateView> : <><form className="filter-row" onSubmit={(event) => { event.preventDefault(); void load(); }}><label htmlFor="usage-task">Tarefa (opcional)<input id="usage-task" value={taskId} onChange={(event) => setTaskId(event.target.value)} placeholder="ID persistido" /></label><label htmlFor="usage-period">Período (opcional)<input id="usage-period" value={period} onChange={(event) => setPeriod(event.target.value)} placeholder="período retornado pelo servidor" /></label><button className="button button-subtle" disabled={status === 'loading'}>Filtrar</button></form>{status === 'loading' && !page && <StateView state="loading">Consultando uso atribuído…</StateView>}{status === 'stale' && <StateView state="stale"><span>{message || 'O consumo exibido pode estar desatualizado.'}</span><button className="button button-subtle" onClick={() => void load()}>Atualizar leitura</button></StateView>}{summary && <div className="cards-grid"><article className="metric-card"><span>Unidades</span><strong>{summary.units}</strong><small>domínio {summary.costDomain}</small></article><article className="metric-card"><span>Custo total</span><strong>{summary.costAvailable && summary.totalCost !== null ? `${summary.totalCost} ${summary.currency ?? ''}` : 'Indisponível'}</strong><small>{summary.missingCostCount ? `${summary.missingCostCount} item(ns) sem custo` : `estado ${summary.costStatus}`}</small></article><article className="metric-card"><span>Escopo</span><strong>{String(page.permissions.scope ? 'Autorizado' : 'Retornado')}</strong><small>{summary.adsExcluded ? 'Ads excluído deste resumo' : 'Domínio não informado'}</small></article></div>}{summary && !summary.costAvailable && <StateView state="stale">Custo não mensurável neste recorte; isso não significa custo zero ou gratuidade.</StateView>}{page && page.items.length === 0 ? <StateView state="empty">Nenhum uso atribuído neste contexto e filtro.</StateView> : page && <div className="table-scroll"><table><caption className="sr-only">Uso atribuído por tarefa e agente</caption><thead><tr><th>Tarefa</th><th>Agente</th><th>Unidades</th><th>Custo</th><th>Período</th></tr></thead><tbody>{page.items.map((item) => <tr key={item.id}><td>{item.taskId ?? 'não informado'}</td><td>{item.agentId ?? 'não informado'}</td><td>{item.units}</td><td>{item.costAvailable && item.cost !== null ? `${item.cost} ${item.currency ?? ''}` : 'Indisponível'}</td><td>{item.period ?? 'não informado'}</td></tr>)}</tbody></table></div>}{page && <p className="muted">Mutação externa: {page.externalMutation ? 'reportada pelo servidor' : 'não executada'} · escopo de leitura revalidado pelo servidor.</p>}</>}</section>;
}
