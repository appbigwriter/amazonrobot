import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { AccessGrant, AutonomyRuleItem } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function AccessGovernancePanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [grants, setGrants] = useState<AccessGrant[]>([]);
  const [rules, setRules] = useState<AutonomyRuleItem[]>([]);
  const [userId, setUserId] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [role, setRole] = useState('operator');
  const [issuedToken, setIssuedToken] = useState<string | null>(null);
  const [ruleRef, setRuleRef] = useState('auto-pricing-small');
  const [actionClass, setActionClass] = useState('pricing_adjustment');
  const [minAmount, setMinAmount] = useState('0');
  const [maxAmount, setMaxAmount] = useState('50');
  const [simAmount, setSimAmount] = useState('25');
  const [simResult, setSimResult] = useState<string>('');
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const canAdmin = Boolean(connected && active && active.permission === 'admin');
  const scopeKey = active ? contextKey(active) : '';

  async function load() {
    if (!active || !connected) return;
    setStatus('loading');
    try {
      const [g, r] = await Promise.all([api.accessGrants(active).catch(() => []), api.autonomyRules(active).catch(() => [])]);
      setGrants(g);
      setRules(r);
      setStatus('idle');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar concessões e autonomia.');
    }
  }

  useEffect(() => {
    setGrants([]);
    setRules([]);
    setIssuedToken(null);
    setSimResult('');
    setMessage('');
    void load();
  }, [scopeKey, connected]);

  async function createGrant(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canAdmin || !userId.trim()) return;
    setStatus('saving');
    setIssuedToken(null);
    try {
      const created = await api.createAccessGrant(active, { userId: userId.trim(), displayName: displayName.trim() || userId.trim(), role });
      setIssuedToken(created.issuedTokenOnce ?? null);
      setUserId('');
      setDisplayName('');
      setMessage(`Acesso concedido para ${created.userId} (${created.role}). Copie o token exibido apenas desta vez.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao conceder acesso.');
    }
  }

  async function revokeGrant(grant: AccessGrant) {
    if (!active || !canAdmin) return;
    setStatus('saving');
    try {
      await api.revokeAccessGrant(active, grant.id, grant.version);
      setMessage(`Acesso de ${grant.userId} revogado com incremento de versão.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao revogar acesso.');
    }
  }

  async function saveRule(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canAdmin || !ruleRef.trim()) return;
    setStatus('saving');
    try {
      const saved = await api.configureAutonomyRule(active, { ruleRef: ruleRef.trim(), actionClass: actionClass.trim(), minAmount, maxAmount });
      setMessage(`Regra de autonomia ${saved.ruleRef} salva (rev ${saved.revision}).`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao configurar regra de autonomia.');
    }
  }

  async function simulate(rule: AutonomyRuleItem) {
    if (!active || !connected) return;
    setStatus('loading');
    try {
      const res = await api.simulateAutonomyRule(active, rule.ruleRef, rule.actionClass, simAmount);
      setSimResult(`Simulação ${rule.ruleRef} (${simAmount} ${rule.currency}): ${String(res.status)} (${String(res.reason ?? res.mode ?? '')})`);
      setStatus('idle');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha na simulação de autonomia.');
    }
  }

  async function revokeRule(rule: AutonomyRuleItem) {
    if (!active || !canAdmin) return;
    setStatus('saving');
    try {
      await api.revokeAutonomyRule(active, rule.ruleRef, rule.version);
      setMessage(`Regra ${rule.ruleRef} revogada.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao revogar regra.');
    }
  }

  return (
    <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
      <div className="panel-heading">
        <div>
          <h2>Governança dinâmica de acessos e autonomia</h2>
          <p className="muted">Concessões contextuais persistidas com token hash SHA-256, revogação imediata e simulação de regras de autonomia sem execução externa.</p>
        </div>
        <button className="button button-subtle" onClick={() => void load()} disabled={!connected || status === 'loading'}>Atualizar</button>
      </div>
      {!connected ? <StateView state="empty">Conecte uma chave de acesso para gerenciar papéis e autonomia.</StateView> : (
        <div className="stack">
          <h3>Usuários e papéis no contexto</h3>
          {grants.length === 0 ? <p className="muted">Nenhuma concessão dinâmica cadastrada neste contexto (somente tokens de ambiente).</p> : (
            <ul className="queue-list">
              {grants.map((g) => (
                <li key={g.id}>
                  <span><strong>{g.displayName}</strong> ({g.userId}) · {g.role} · pv{g.permissionsVersion}</span>
                  <span className="button-row">
                    <span className={`status-chip ${g.active ? 'status-ready' : 'status-error'}`}>{g.active ? 'Ativo' : 'Revogado'}</span>
                    {canAdmin && g.active && <button type="button" className="button button-subtle" onClick={() => void revokeGrant(g)}>Revogar</button>}
                  </span>
                </li>
              ))}
            </ul>
          )}
          {issuedToken && <div className="state state-stale" role="status">Token opaco emitido uma única vez (não será exibido novamente): <code>{issuedToken}</code></div>}
          {canAdmin && (
            <form className="form-grid" onSubmit={(e) => void createGrant(e)}>
              <div className="two-column">
                <label>ID do usuário<input value={userId} onChange={(e) => setUserId(e.target.value)} placeholder="ex.: analista-br" required /></label>
                <label>Nome de exibição<input value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="ex.: Ana (Operação BR)" /></label>
                <label>Papel<select value={role} onChange={(e) => setRole(e.target.value)}><option value="reader">Leitor (reader)</option><option value="operator">Operador (operator)</option><option value="reviewer">Revisor (reviewer)</option><option value="admin">Administrador (admin)</option></select></label>
              </div>
              <button className="button button-primary" disabled={status === 'saving' || !userId.trim()}>Conceder acesso contextual</button>
            </form>
          )}

          <h3>Regras de autonomia persistentes</h3>
          <div className="filter-row">
            <label>Valor p/ simular<input value={simAmount} onChange={(e) => setSimAmount(e.target.value)} inputMode="decimal" /></label>
          </div>
          {rules.length === 0 ? <p className="muted">Nenhuma regra de autonomia cadastrada.</p> : (
            <ul className="queue-list">
              {rules.map((r) => (
                <li key={r.id}>
                  <span><strong>{r.ruleRef}</strong> ({r.actionClass}) · {r.minAmount} a {r.maxAmount} {r.currency} · rev {r.revision}</span>
                  <span className="button-row">
                    <span className={`status-chip ${r.status === 'active' ? 'status-ready' : 'status-error'}`}>{r.status}</span>
                    <button type="button" className="button button-subtle" onClick={() => void simulate(r)}>Simular</button>
                    {canAdmin && r.status === 'active' && <button type="button" className="button button-subtle" onClick={() => void revokeRule(r)}>Revogar</button>}
                  </span>
                </li>
              ))}
            </ul>
          )}
          {simResult && <p className="connection-notice" role="status">{simResult}</p>}
          {canAdmin && (
            <form className="form-grid" onSubmit={(e) => void saveRule(e)}>
              <div className="two-column">
                <label>Referência da regra<input value={ruleRef} onChange={(e) => setRuleRef(e.target.value)} required /></label>
                <label>Classe de ação<input value={actionClass} onChange={(e) => setActionClass(e.target.value)} required /></label>
                <label>Mínimo<input value={minAmount} onChange={(e) => setMinAmount(e.target.value)} inputMode="decimal" required /></label>
                <label>Máximo<input value={maxAmount} onChange={(e) => setMaxAmount(e.target.value)} inputMode="decimal" required /></label>
              </div>
              <button className="button button-primary" disabled={status === 'saving'}>Salvar regra de autonomia</button>
            </form>
          )}
          {message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}
        </div>
      )}
    </section>
  );
}
