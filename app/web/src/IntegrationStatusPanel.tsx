import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { IntegrationStatus } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { integrationConfigLabel, integrationSyncClass, integrationSyncLabel } from '../../ui/integration';

export function IntegrationStatusPanel({ active, api, connected, initial }: { active: OperationContext | null; api: ApiClient; connected: boolean; initial: IntegrationStatus | null }) {
  const [status, setStatus] = useState<IntegrationStatus | null>(initial);
  const [state, setState] = useState<'idle' | 'loading' | 'error' | 'stale' | 'forbidden'>('idle');
  const [message, setMessage] = useState('');
  const resultRef = useRef<HTMLDivElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const loadedRef = useRef(false);

  async function load() {
    if (!active || !connected) return;
    setState('loading'); setMessage('');
    try { loadedRef.current = true; setStatus(await api.integrationStatus(active)); setState('idle'); }
    catch (error) { const apiError = error instanceof ApiError ? error : null; setState(apiError?.status === 403 ? 'forbidden' : status ? 'stale' : 'error'); setMessage(apiError?.message ?? 'Não foi possível atualizar o estado das integrações.'); }
  }
  useEffect(() => { setStatus(initial); setState('idle'); setMessage(''); }, [active?.id, connected, initial]);
  useEffect(() => { if (loadedRef.current && state === 'idle' && status) resultRef.current?.focus(); }, [state, status]);
  useEffect(() => { if (state === 'error' || state === 'stale' || state === 'forbidden') messageRef.current?.focus(); }, [state]);
  const syncStatus = status?.amazon.syncStatus ?? 'not_started';
  return <section className="panel integration-panel" aria-busy={state === 'loading'}><div className="panel-heading"><div><h2>Estado das integrações</h2><p className="muted">Configuração retornada pelo servidor; este painel não valida credenciais externas nem expõe segredos.</p></div><button className="button button-subtle" onClick={() => void load()} disabled={!connected || state === 'loading'}>{state === 'loading' ? 'Atualizando…' : 'Atualizar estado'}</button></div>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar integrações.</StateView> : state === 'forbidden' ? <div ref={messageRef} tabIndex={-1}><StateView state="forbidden">O servidor não autorizou consultar integrações neste contexto.</StateView></div> : state === 'error' ? <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => void load()}>{message}</StateView></div> : <>{state === 'stale' && <div ref={messageRef} tabIndex={-1}><StateView state="stale"><span>{message || 'O estado exibido pode estar desatualizado.'}</span><button className="button button-subtle" onClick={() => void load()}>Atualizar estado</button></StateView></div>}{!status ? <StateView state="empty">O estado das integrações ainda não foi retornado.</StateView> : <div ref={resultRef} tabIndex={-1} className="integration-grid" aria-live="polite" aria-label="Estado das integrações"><div><strong>Amazon</strong><span className={`status-chip ${status.amazon.configured ? 'status-pending' : 'status-empty'}`}>{integrationConfigLabel(status.amazon.configured, status.amazon.mode)}</span><span className={`status-chip ${integrationSyncClass(syncStatus)}`}>{integrationSyncLabel(syncStatus)}</span><small>Registros processados: {status.amazon.itemsSeen}{status.amazon.hasMore ? ' · há mais registros' : ''}</small><small>{status.amazon.lastImportAt ? `Última importação: ${new Date(status.amazon.lastImportAt).toLocaleString('pt-BR')}` : status.amazon.lastErrorCode ? `Último erro: ${status.amazon.lastErrorCode}` : 'Nenhuma importação registrada'}</small></div><div><strong>Assistente</strong><span className={`status-chip ${status.openai.configured ? 'status-pending' : 'status-empty'}`}>{status.openai.configured ? 'Configurado' : 'Não configurado'}</span><small>A confirmação ocorre ao usar o assistente</small></div><div><strong>Dados</strong><span className={`status-chip ${status.database.connected ? 'status-pending' : 'status-error'}`}>{status.database.connected ? 'Conexão informada' : 'Indisponível'}</span><small>O estado foi retornado pelo sistema</small></div></div>}{message && state === 'idle' && <p className="connection-notice" role="status">{message}</p>}</>}</section>;
}
