import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { PauseBarrier } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { pauseStatusClass, pauseStatusLabel } from '../../ui/pause';

export function PauseControlPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [pause, setPause] = useState<PauseBarrier | null>(null);
  const [reason, setReason] = useState('');
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const requestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : '';
  const canDecide = Boolean(active && (active.permission === 'approve' || active.permission === 'admin'));

  async function load(requestId = ++requestRef.current) {
    if (!active || !connected) return;
    setStatus('loading'); setMessage('');
    try {
      const next = await api.pauseState(active);
      if (requestId !== requestRef.current) return;
      setPause(next); setStatus('idle');
    } catch (error) {
      if (requestId !== requestRef.current) return;
      setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar a barreira de pausa.');
    }
  }
  useEffect(() => {
    const requestId = ++requestRef.current;
    setPause(null); setReason(''); setMessage(''); setStatus('idle');
    if (!connected && wasConnectedRef.current) offlineRef.current?.focus();
    wasConnectedRef.current = connected;
    if (active && connected) void load(requestId);
  }, [scopeKey, connected, api]);
  useEffect(() => { if (status === 'error' || message) messageRef.current?.focus(); }, [status, message]);

  async function mutate(action: 'request' | 'confirm' | 'resume') {
    if (!active || !pause || !canDecide) return;
    const requestId = ++requestRef.current;
    setStatus('saving'); setMessage('');
    try {
      const next = action === 'request' ? await api.requestPause(active, reason.trim()) : action === 'confirm' ? await api.confirmPause(active, pause.version) : await api.resumePause(active, pause.version);
      if (requestId !== requestRef.current) return;
      setPause(next); setReason(''); setStatus('idle'); setMessage(action === 'resume' ? 'Retomada registrada no servidor.' : action === 'confirm' ? 'Pausa confirmada no servidor.' : 'Solicitação de pausa registrada; ainda requer confirmação.');
    } catch (error) {
      if (requestId !== requestRef.current) return;
      setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível atualizar a barreira de pausa.');
    }
  }

  return <section className="panel" aria-busy={status === 'loading' || status === 'saving'}><div className="panel-heading"><div><h2>Controle de pausa</h2><p className="muted">Barreira persistida para reter ações até uma decisão autorizada. O servidor revalida papel e versão.</p></div><span className={`status-chip ${connected && pause ? pauseStatusClass(pause.status) : 'status-empty'}`}>{connected && pause ? pauseStatusLabel(pause.status) : 'Não consultado'}</span></div>{!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar a pausa deste contexto.</StateView></div> : status === 'loading' && !pause ? <StateView state="loading">Consultando barreira persistida…</StateView> : status === 'error' && !pause ? <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => void load()}>{message}</StateView></div> : pause ? <><dl className="detail-list"><div><dt>Geração</dt><dd>{pause.generation}</dd></div><div><dt>Versão</dt><dd>{pause.version}</dd></div><div><dt>Solicitada por</dt><dd>{pause.requestedBy ?? 'Não informado'}</dd></div></dl>{pause.reason && <p><strong>Motivo:</strong> {pause.reason}</p>}{canDecide ? <>{pause.status === 'running' && <div className="form-grid"><label>Motivo da pausa (mínimo 5 caracteres)<textarea value={reason} onChange={(event) => setReason(event.target.value)} rows={3} minLength={5} disabled={status === 'saving'} placeholder="Explique por que ações devem ser retidas." /></label><button className="button button-subtle" disabled={status === 'saving' || reason.trim().length < 5} onClick={() => void mutate('request')}>{status === 'saving' ? 'Enviando…' : 'Solicitar pausa'}</button></div>}{pause.status === 'requested' && <button className="button button-primary" disabled={status === 'saving'} onClick={() => void mutate('confirm')}>{status === 'saving' ? 'Confirmando…' : 'Confirmar pausa'}</button>}{pause.status === 'paused' && <button className="button button-primary" disabled={status === 'saving'} onClick={() => void mutate('resume')}>{status === 'saving' ? 'Retomando…' : 'Retomar operação'}</button>}</> : <p className="muted">Somente reviewer/admin pode solicitar, confirmar ou retomar a pausa; demais papéis têm leitura.</p>}{status === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => void load()}>{message}</StateView></div>}{message && status !== 'error' && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role="status">{message}</p></div>}</> : null}</section>;
}
