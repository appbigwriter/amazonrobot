import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { AuditEvent } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { attentionEvents } from '../../ui/notifications';
import { StateView } from '../../ui/components';

const resultLabels: Record<string, string> = { failed: 'Falhou', unknown: 'Resultado desconhecido', partial: 'Resultado parcial', blocked: 'Bloqueado', error: 'Erro' };

export function NotificationsPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [items, setItems] = useState<AuditEvent[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error'>('idle');
  const [message, setMessage] = useState('');
  async function load() {
    if (!active || !connected) return;
    setStatus('loading'); setMessage('');
    try { const page = await api.auditPage(active, { limit: 50 }); setItems(attentionEvents(page.items)); setStatus('idle'); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar os avisos operacionais.'); }
  }
  useEffect(() => { setItems([]); void load(); }, [active?.id, connected]);
  return <section className="panel" aria-busy={status === 'loading'}><div className="panel-heading"><div><h2>Avisos operacionais</h2><p className="muted">Eventos de falha, bloqueio ou resultado inconclusivo derivados da auditoria deste contexto.</p></div><button className="button button-subtle" onClick={() => void load()} disabled={!connected || status === 'loading'}>Atualizar</button></div><p className="connection-notice" role="note">Esta tela não representa uma caixa de notificações persistida: ainda não há endpoint de leitura/marcação. Os avisos abaixo são uma leitura atual da auditoria.</p>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar avisos.</StateView> : status === 'loading' ? <StateView state="loading">Consultando eventos que exigem atenção…</StateView> : status === 'error' ? <StateView state="error" onRetry={() => void load()}>{message}</StateView> : items.length === 0 ? <StateView state="empty">Nenhum evento de atenção retornado neste contexto.</StateView> : <ol className="notification-list">{items.map((item) => <li key={item.id}><div className="panel-heading"><strong>{resultLabels[item.result] ?? item.result}</strong><span className="status-chip status-stale">Atenção</span></div><p>{item.action} · {item.objectType}/{item.objectId}</p><p className="muted">{item.occurredAt ?? 'data não informada'} · ator {item.actorId ?? 'não informado'}</p>{item.references.length > 0 && <p className="muted">Referências autorizadas: {item.references.map((reference) => reference.id).join(', ')}</p>}</li>)}</ol>}</section>;
}
