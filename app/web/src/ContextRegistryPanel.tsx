import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function ContextRegistryPanel({ active, api, connected, onRegistered }: { active: OperationContext | null; api: ApiClient; connected: boolean; onRegistered: (context: OperationContext) => void }) {
  const [accountId, setAccountId] = useState('');
  const [accountName, setAccountName] = useState('');
  const [marketplaceId, setMarketplaceId] = useState('');
  const [marketplaceName, setMarketplaceName] = useState('');
  const [language, setLanguage] = useState('en_US');
  const [status, setStatus] = useState<'idle' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const canManage = Boolean(connected && active && active.permission === 'admin');

  useEffect(() => {
    if (!active) return;
    setAccountId(active.accountId);
    setAccountName(active.accountName);
    setMarketplaceId(active.marketplaceId);
    setMarketplaceName(active.marketplaceName);
  }, [active && contextKey(active)]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canManage || !accountId.trim() || !marketplaceId.trim() || !accountName.trim() || !marketplaceName.trim()) return;
    setStatus('saving');
    setMessage('Persistindo contexto autorizado…');
    try {
      const saved = await api.registerContext(active, { accountId, accountName, marketplaceId, marketplaceName, language });
      setMessage(`Contexto ${saved.accountName} · ${saved.marketplaceName} registrado e disponível para seleção.`);
      onRegistered(saved);
      setStatus('idle');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível registrar o contexto.');
    }
  }

  return <section className="panel" aria-busy={status === 'saving'}>
    <div className="panel-heading"><div><h2>Registro de contas e marketplaces</h2><p className="muted">Cadastre o contexto no banco para que ele possa ser descoberto e selecionado. O servidor revalida o escopo do administrador.</p></div><span className={`status-chip ${canManage ? 'status-ready' : 'status-empty'}`}>{canManage ? 'Administrador' : 'Somente leitura'}</span></div>
    {!connected ? <StateView state="empty">Conecte uma chave de acesso para registrar contextos.</StateView> : !canManage ? <StateView state="forbidden">Somente administradores podem registrar contas e marketplaces.</StateView> : <form className="form-grid" onSubmit={(event) => void submit(event)}>
      <div className="two-column"><label>ID da conta/Seller<input value={accountId} onChange={(event) => setAccountId(event.target.value)} required /></label><label>Nome da conta<input value={accountName} onChange={(event) => setAccountName(event.target.value)} required /></label><label>Marketplace ID<input value={marketplaceId} onChange={(event) => setMarketplaceId(event.target.value)} required /></label><label>Nome do marketplace<input value={marketplaceName} onChange={(event) => setMarketplaceName(event.target.value)} required /></label><label>Idioma do listing<input value={language} onChange={(event) => setLanguage(event.target.value)} maxLength={20} required /></label></div>
      <button className="button button-primary" disabled={status === 'saving'}>{status === 'saving' ? 'Registrando…' : 'Registrar contexto'}</button>
    </form>}
    {message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}
  </section>;
}
