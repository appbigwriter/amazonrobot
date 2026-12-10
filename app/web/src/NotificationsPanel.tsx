import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { NotificationDeliveryEvent, NotificationDeliveryPreview, NotificationDeliveryReconciliation, NotificationItem, NotificationPreferences } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import { groupNotifications, notificationDeliveryClass, notificationDeliveryIsError, notificationDeliveryLabel, notificationSeverityClass, notificationSeverityLabel } from '../../ui/notifications';
import { StateView } from '../../ui/components';
import { contextNoticeLive, contextNoticeRole } from '../../ui/context';

const channelLabels: Record<string, string> = { internal: 'Dentro da aplicação', email: 'E-mail', sms: 'SMS', webhook: 'Webhook' };
const providerStatuses: Array<[string, string]> = [['unknown', 'Desconhecido / timeout'], ['accepted', 'Aceito'], ['delivered', 'Entregue'], ['failed', 'Falhou'], ['suppressed', 'Suprimido'], ['expired', 'Expirado']];

function NotificationRow({ item, saving, canPrepare, onRead, onPrepare, onReconcile, onHistory }: { item: NotificationItem; saving: boolean; canPrepare: boolean; onRead: (item: NotificationItem) => void; onPrepare: (item: NotificationItem, channel: string) => Promise<NotificationDeliveryPreview | null>; onReconcile: (item: NotificationItem, providerStatus: string | null) => Promise<NotificationDeliveryReconciliation | null>; onHistory: (item: NotificationItem) => Promise<NotificationDeliveryEvent[] | null> }) {
  const [channel, setChannel] = useState('internal');
  const [preview, setPreview] = useState<NotificationDeliveryPreview | null>(null);
  const [providerStatus, setProviderStatus] = useState('unknown');
  const [reconciliation, setReconciliation] = useState<NotificationDeliveryReconciliation['reconciliation'] | null>(null);
  const [history, setHistory] = useState<NotificationDeliveryEvent[] | null>(null);
  const previewRef = useRef<HTMLDivElement | null>(null);
  const reconciliationRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => { if (preview && notificationDeliveryIsError(preview.status)) previewRef.current?.focus(); if (reconciliation && notificationDeliveryIsError(reconciliation.status)) reconciliationRef.current?.focus(); }, [preview, reconciliation]);
  async function prepare() { const result = await onPrepare(item, channel); if (result) setPreview(result); }
  async function reconcile() { const result = await onReconcile(item, providerStatus === 'unknown' ? null : providerStatus); if (result) setReconciliation(result.reconciliation); }
  async function loadHistory() { const result = await onHistory(item); if (result) setHistory(result); }
  return <li className={item.read ? 'notification-read' : undefined}>
    <div className="panel-heading"><strong>{item.title}</strong><span className={`status-chip ${notificationSeverityClass(item.severity, item.read)}`}>{notificationSeverityLabel(item.severity)}</span></div>
    <p>{item.eventType} · {item.objectRef}</p>
    <p className="muted">{item.occurredAt ?? 'data não informada'} · entrega <span className={`status-chip ${notificationDeliveryClass(item.deliveryStatus)}`}>{notificationDeliveryLabel(item.deliveryStatus)}</span> · tentativas {item.deliveryAttempts}</p>
    {item.evidenceRefs.length > 0 && <p className="muted">Evidências: {item.evidenceRefs.join(' · ')}</p>}
    <div className="button-row">
      {!item.read && <button className="button button-subtle" onClick={() => onRead(item)} disabled={saving}>Marcar como lida</button>}
      <button type="button" className="button button-subtle" onClick={() => void loadHistory()} disabled={saving}>Histórico de entrega</button>
      {canPrepare && <><label>Canal<select value={channel} onChange={(event) => setChannel(event.target.value)} disabled={saving}><option value="internal">Interno</option><option value="email">E-mail</option><option value="sms">SMS</option><option value="webhook">Webhook</option></select></label><button className="button button-subtle" onClick={() => void prepare()} disabled={saving}>{saving ? 'Preparando…' : 'Preparar prévia'}</button><label>Retorno<select value={providerStatus} onChange={(event) => setProviderStatus(event.target.value)} disabled={saving}>{providerStatuses.map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label><button className="button button-subtle" onClick={() => void reconcile()} disabled={saving}>{saving ? 'Reconciliando…' : 'Reconciliar status'}</button></>}
    </div>
    {history && <div className="muted" style={{ marginTop: 8 }}>{history.length === 0 ? 'Nenhum evento de entrega registrado.' : <ul>{history.map((ev, idx) => <li key={ev.id || String(idx)}>{ev.channel} · {ev.status}{ev.providerStatus ? ` (${ev.providerStatus})` : ''}{ev.occurredAt ? ` · ${ev.occurredAt}` : ''}</li>)}</ul>}</div>}
    {preview && <div ref={previewRef} tabIndex={notificationDeliveryIsError(preview.status) ? -1 : undefined} className={`state ${preview.status === 'pending' ? 'state-pending' : preview.status === 'suppressed' ? 'state-stale' : 'state-error'}`} role={notificationDeliveryIsError(preview.status) ? 'alert' : 'status'} aria-live={notificationDeliveryIsError(preview.status) ? 'assertive' : 'polite'}>Prévia {notificationDeliveryLabel(preview.status).toLowerCase()}. {preview.reason ? `Motivo: ${preview.reason}.` : 'Nenhum envio foi executado.'}</div>}
    {reconciliation && <div ref={reconciliationRef} tabIndex={notificationDeliveryIsError(reconciliation.status) ? -1 : undefined} className={`state ${reconciliation.status === 'delivered' ? 'state-pending' : reconciliation.status === 'unknown' ? 'state-stale' : reconciliation.status === 'failed' ? 'state-error' : 'state-pending'}`} role={notificationDeliveryIsError(reconciliation.status) ? 'alert' : 'status'} aria-live={notificationDeliveryIsError(reconciliation.status) ? 'assertive' : 'polite'}>Reconciliação: {notificationDeliveryLabel(reconciliation.status).toLowerCase()}. {reconciliation.retry === 'reconcile_first' ? 'Confirme o retorno antes de repetir.' : reconciliation.retry === true ? 'Nova tentativa idempotente pode ser avaliada pelo servidor.' : 'Nenhum envio foi executado pela UI.'}</div>}
  </li>;
}

export function NotificationsPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [preferences, setPreferences] = useState<NotificationPreferences | null>(null);
  const [preferenceDraft, setPreferenceDraft] = useState<{ channels: Record<string, boolean>; frequency: string } | null>(null);
  const [nextCursor, setNextCursor] = useState<number | null>(null);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [severityFilter, setSeverityFilter] = useState('');
  const [eventTypeFilter, setEventTypeFilter] = useState('');
  const canConfigure = Boolean(active && (active.permission === 'operate' || active.permission === 'admin'));
  const groups = groupNotifications(items);
  const listRef = useRef<HTMLOListElement | null>(null);
  const emptyRef = useRef<HTMLDivElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const focusMessageRef = useRef(false);
  const focusListRef = useRef(false);
  const loadRequestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : '';

  async function load(focus = false, reset = true, filterOverride?: { severity?: string; eventType?: string }) {
    const requestId = ++loadRequestRef.current;
    if (!active || !connected) return;
    if (focus) focusListRef.current = true;
    setStatus('loading'); setMessage('');
    try { const [page, prefs] = await Promise.all([api.notifications(active, { unread: unreadOnly, severity: (filterOverride?.severity ?? severityFilter) || undefined, eventType: (filterOverride?.eventType ?? eventTypeFilter).trim() || undefined, limit: 50, cursor: reset ? undefined : nextCursor ?? undefined }), api.notificationPreferences(active)]); if (requestId !== loadRequestRef.current) return; setItems((current) => reset ? page.items : [...current, ...page.items]); setNextCursor(page.nextCursor); setPreferences(prefs); setPreferenceDraft({ channels: Object.fromEntries(Object.keys(channelLabels).map((channel) => [channel, Boolean(prefs.requestedChannels[channel] ?? prefs.channels[channel])])), frequency: prefs.frequency }); setStatus('idle'); }
    catch (error) { if (requestId !== loadRequestRef.current) return; focusMessageRef.current = true; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar notificações.'); }
  }
  useEffect(() => { setItems([]); setNextCursor(null); setPreferences(null); setPreferenceDraft(null); setSeverityFilter(''); setEventTypeFilter(''); void load(false, true, { severity: '', eventType: '' }); }, [scopeKey, connected, unreadOnly]);
  useEffect(() => { if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [connected]);
  function applyFilters(event: React.FormEvent<HTMLFormElement>) { event.preventDefault(); setItems([]); setNextCursor(null); void load(true, true); }

  async function markRead(item: NotificationItem) {
    if (!active || item.read) return;
    const requestId = loadRequestRef.current;
    setStatus('saving'); setMessage('Marcando como lida…');
    try { const updated = await api.markNotificationRead(active, item.id, item.version); if (requestId !== loadRequestRef.current) return; setItems((current) => current.map((entry) => entry.id === updated.id ? updated : entry)); focusMessageRef.current = true; setStatus('idle'); setMessage('Notificação marcada como lida.'); }
    catch (error) { if (requestId !== loadRequestRef.current) return; focusMessageRef.current = true; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível marcar a notificação.'); }
  }

  async function prepareDelivery(item: NotificationItem, channel: string): Promise<NotificationDeliveryPreview | null> {
    if (!active || !canConfigure) return null;
    const requestId = loadRequestRef.current;
    setStatus('saving'); setMessage('Preparando prévia de entrega; nenhum envio será executado…');
    try { const result = await api.prepareNotificationDelivery(active, item.id, channel); if (requestId !== loadRequestRef.current) return null; focusMessageRef.current = true; setStatus('idle'); setMessage(result.status === 'pending' ? 'Prévia preparada; nenhum envio foi executado.' : `Entrega ${notificationDeliveryLabel(result.status).toLowerCase()}.`); return result; }
    catch (error) { if (requestId !== loadRequestRef.current) return null; focusMessageRef.current = true; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar a prévia de entrega.'); return null; }
  }

  async function reconcileDelivery(item: NotificationItem, providerStatus: string | null): Promise<NotificationDeliveryReconciliation | null> {
    if (!active || !canConfigure) return null;
    const requestId = loadRequestRef.current;
    setStatus('saving'); setMessage('Reconciliando retorno de entrega; nenhum provider será chamado…');
    try { const result = await api.reconcileNotificationDelivery(active, item.id, providerStatus, item.version); if (requestId !== loadRequestRef.current) return null; setItems((current) => current.map((entry) => entry.id === result.item.id ? result.item : entry)); focusMessageRef.current = true; setStatus('idle'); setMessage(`Status de entrega atualizado: ${notificationDeliveryLabel(result.reconciliation.status)}.`); return result; }
    catch (error) { if (requestId !== loadRequestRef.current) return null; focusMessageRef.current = true; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível reconciliar o status de entrega.'); return null; }
  }

  async function fetchHistory(item: NotificationItem): Promise<NotificationDeliveryEvent[] | null> {
    if (!active || !connected) return null;
    try { return await api.notificationDeliveryHistory(active, item.id); }
    catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar histórico de entrega.'); return null; }
  }

  async function savePreferences(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!active || !preferences || !preferenceDraft || !canConfigure) return;
    const requestId = loadRequestRef.current;
    setStatus('saving'); setMessage('Salvando preferências…');
    try { const updated = await api.updateNotificationPreferences(active, { channels: preferenceDraft.channels, frequency: preferenceDraft.frequency, quietHours: preferences.quietHours, expectedVersion: preferences.version }); if (requestId !== loadRequestRef.current) return; setPreferences(updated); setPreferenceDraft({ channels: Object.fromEntries(Object.keys(channelLabels).map((channel) => [channel, Boolean(updated.requestedChannels[channel] ?? updated.channels[channel])])), frequency: updated.frequency }); focusMessageRef.current = true; setStatus('idle'); setMessage('Preferências salvas; canais externos continuam pendentes de configuração/autorização.'); }
    catch (error) { if (requestId !== loadRequestRef.current) return; focusMessageRef.current = true; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível salvar preferências.'); }
  }

  useEffect(() => { if (focusMessageRef.current) { focusMessageRef.current = false; messageRef.current?.focus(); } else if (focusListRef.current && status === 'idle') { focusListRef.current = false; (items.length ? listRef.current : emptyRef.current)?.focus(); } }, [status, items, preferences, message]);

  return <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
    <div className="panel-heading"><div><h2>Notificações</h2><p className="muted">Avisos internos persistidos no contexto atual, com agrupamento e preferências server-authoritative.</p></div><button className="button button-subtle" onClick={() => void load(true)} disabled={!connected || status === 'loading' || status === 'saving'}>Atualizar</button></div>
    {!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar notificações.</StateView></div> : status === 'loading' && !preferences ? <StateView state="loading">Consultando notificações persistidas…</StateView> : status === 'error' && !preferences ? <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => void load(true)}>{message}</StateView></div> : <>
      <form className="filter-row" onSubmit={applyFilters}><label className="inline-check"><input type="checkbox" checked={unreadOnly} onChange={(event) => setUnreadOnly(event.target.checked)} disabled={status === 'saving'} /> Somente não lidas</label><label>Severidade<select value={severityFilter} onChange={(event) => setSeverityFilter(event.target.value)} disabled={status === 'saving'}><option value="">Todas</option><option value="critical">Crítico</option><option value="warning">Atenção</option><option value="notice">Aviso</option><option value="info">Informativo</option></select></label><label>Tipo de evento<input value={eventTypeFilter} onChange={(event) => setEventTypeFilter(event.target.value)} placeholder="opcional" disabled={status === 'saving'} /></label><button className="button button-subtle" disabled={status === 'loading' || status === 'saving'}>Filtrar</button><span className="muted">{items.filter((item) => !item.read).length} não lida(s) · {groups.length} grupo(s)</span></form>
      {items.length === 0 ? <div ref={emptyRef} tabIndex={-1}><StateView state="empty">Nenhuma notificação encontrada neste contexto.</StateView></div> : <ol ref={listRef} tabIndex={-1} aria-live="polite" className="notification-list">{groups.map((group) => <li key={`${active ? contextKey(active) : 'none'}:${group.key}`} className="notification-group"><div className="panel-heading"><strong>{group.key === group.items[0].id ? 'Aviso individual' : `Grupo ${group.key}`}</strong><span className="status-chip status-empty">{group.items.length} aviso(s)</span></div><ol>{group.items.map((item) => <NotificationRow item={item} saving={status === 'saving'} canPrepare={canConfigure} onRead={markRead} onPrepare={prepareDelivery} onReconcile={reconcileDelivery} onHistory={fetchHistory} key={`${active ? contextKey(active) : 'none'}:${item.id}`} />)}</ol></li>)}</ol>}
      {nextCursor !== null && <button className="button button-subtle" onClick={() => void load(true, false)} disabled={status === 'loading' || status === 'saving'}>{status === 'loading' ? 'Carregando…' : 'Carregar notificações anteriores'}</button>}
      {preferences && preferenceDraft && <form className="panel notification-preferences" onSubmit={(event) => void savePreferences(event)}><h3>Preferências</h3><p className="muted">Canais externos não são enviados nesta aplicação; quando solicitados, o servidor os mantém como pendentes até configuração e autorização.</p><div className="channel-grid">{Object.entries(channelLabels).map(([channel, label]) => <label key={channel}><input type="checkbox" name={channel} checked={Boolean(preferenceDraft.channels[channel])} onChange={(event) => setPreferenceDraft((current) => current ? { ...current, channels: { ...current.channels, [channel]: event.target.checked } } : current)} disabled={!canConfigure || status === 'saving'} /> {label}{channel !== 'internal' && <small> · configuração pendente</small>}</label>)}</div><label>Frequência<select name="frequency" value={preferenceDraft.frequency} onChange={(event) => setPreferenceDraft((current) => current ? { ...current, frequency: event.target.value } : current)} disabled={!canConfigure || status === 'saving'}><option value="immediate">Imediata</option><option value="digest">Resumo</option><option value="off">Desativada</option></select></label><button className="button button-primary" disabled={!canConfigure || status === 'saving'}>{status === 'saving' ? 'Salvando…' : 'Salvar preferências'}</button>{!canConfigure && <p className="muted">Somente operador/admin pode alterar preferências; o servidor revalida a autorização.</p>}</form>}
      {message && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role={status === 'error' ? 'alert' : 'status'}>{message}</p></div>}
    </>}
  </section>;
}
