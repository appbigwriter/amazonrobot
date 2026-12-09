import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { PauseBarrier } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

const labels: Record<string, string> = { running: 'Operação ativa', requested: 'Pausa solicitada', paused: 'Operação pausada' };

export function PauseControlPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [pause, setPause] = useState<PauseBarrier | null>(null);
  const [reason, setReason] = useState('');
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const canDecide = Boolean(active && (active.permission === 'approve' || active.permission === 'admin'));

  async function load() {
    if (!active || !connected) return;
    setStatus('loading'); setMessage('');
    try { setPause(await api.pauseState(active)); setStatus('idle'); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar a barreira de pausa.'); }
  }
  useEffect(() => { setPause(null); setReason(''); setMessage(''); void load(); }, [active?.id, connected]);

  async function mutate(action: 'request' | 'confirm' | 'resume') {
    if (!active || !pause || !canDecide) return;
    setStatus('saving'); setMessage('');
    try {
      const next = action === 'request' ? await api.requestPause(active, reason.trim()) : action === 'confirm' ? await api.confirmPause(active, pause.version) : await api.resumePause(active, pause.version);
      setPause(next); setReason(''); setStatus('idle'); setMessage(action === 'resume' ? 'Retomada registrada no servidor.' : action === 'confirm' ? 'Pausa confirmada no servidor.' : 'Solicitação de pausa registrada; ainda requer confirmação.');
    } catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível atualizar a barreira de pausa.'); }
  }

  return <section className="panel" aria-busy={status === 'loading' || status === 'saving'}><div className="panel-heading"><div><h2>Controle de pausa</h2><p className="muted">Barreira persistida para reter ações até uma decisão autorizada. O servidor revalida papel e versão.</p></div><span className={`status-chip ${pause?.status === 'paused' ? 'status-stale' : pause?.status === 'requested' ? 'status-pending' : 'status-ready'}`}>{pause ? labels[pause.status] ?? pause.status : 'Não consultado'}</span></div>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar a pausa deste contexto.</StateView> : status === 'loading' && !pause ? <StateView state="loading">Consultando barreira persistida…</StateView> : status === 'error' && !pause ? <StateView state="error" onRetry={() => void load()}>{message}</StateView> : pause ? <><dl className="detail-list"><div><dt>Geração</dt><dd>{pause.generation}</dd></div><div><dt>Versão</dt><dd>{pause.version}</dd></div><div><dt>Solicitada por</dt><dd>{pause.requestedBy ?? 'Não informado'}</dd></div></dl>{pause.reason && <p><strong>Motivo:</strong> {pause.reason}</p>}{canDecide ? <>{pause.status === 'running' && <div className="form-grid"><label>Motivo da pausa (mínimo 5 caracteres)<textarea value={reason} onChange={(event) => setReason(event.target.value)} rows={3} minLength={5} disabled={status === 'saving'} placeholder="Explique por que ações devem ser retidas." /></label><button className="button button-subtle" disabled={status === 'saving' || reason.trim().length < 5} onClick={() => void mutate('request')}>{status === 'saving' ? 'Enviando…' : 'Solicitar pausa'}</button></div>}{pause.status === 'requested' && <button className="button button-primary" disabled={status === 'saving'} onClick={() => void mutate('confirm')}>{status === 'saving' ? 'Confirmando…' : 'Confirmar pausa'}</button>}{pause.status === 'paused' && <button className="button button-primary" disabled={status === 'saving'} onClick={() => void mutate('resume')}>{status === 'saving' ? 'Retomando…' : 'Retomar operação'}</button>}</> : <p className="muted">Somente reviewer/admin pode solicitar, confirmar ou retomar a pausa; demais papéis têm leitura.</p>}{status === 'error' && <StateView state="error" onRetry={() => void load()}>{message}</StateView>}{message && status !== 'error' && <p className="connection-notice" role="status">{message}</p>}</> : null}</section>;
}
