import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { KnowledgeRule } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

const statusLabels: Record<string, string> = {
  draft: 'Rascunho',
  reviewed: 'Revisada',
  stale: 'Desatualizada',
  conflicting: 'Conflitante',
  retired: 'Aposentada',
};

const statusClass = (status: string) =>
  status === 'reviewed' ? 'status-ready' : status === 'conflicting' ? 'status-error' : status === 'stale' ? 'status-stale' : 'status-empty';

export function KnowledgeRulesPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [rules, setRules] = useState<KnowledgeRule[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [ruleRef, setRuleRef] = useState('');
  const [sourceKind, setSourceKind] = useState<'official' | 'business' | 'inference'>('official');
  const [sourceRef, setSourceRef] = useState('');
  const [consultedAt, setConsultedAt] = useState(() => new Date().toISOString().slice(0, 16));
  const [ruleStatus, setRuleStatus] = useState<'draft' | 'reviewed' | 'stale' | 'conflicting'>('reviewed');
  const [summary, setSummary] = useState('');
  const [affectedDecisions, setAffectedDecisions] = useState('');
  const [revising, setRevising] = useState<KnowledgeRule | null>(null);
  const [revSummary, setRevSummary] = useState('');
  const [revStatus, setRevStatus] = useState<'draft' | 'reviewed' | 'stale' | 'conflicting'>('reviewed');
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));
  const scopeKey = active ? contextKey(active) : '';

  async function load(filterStatus = statusFilter) {
    if (!active || !connected) return;
    setStatus('loading');
    setMessage('');
    try {
      const items = await api.knowledgeRules(active, { status: filterStatus || undefined, latestOnly: true });
      setRules(items);
      setStatus('idle');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar a base de regras.');
    }
  }

  useEffect(() => {
    setRules([]);
    setRevising(null);
    setMessage('');
    void load('');
  }, [scopeKey, connected]);

  async function createRule(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canOperate || !ruleRef.trim() || !summary.trim()) return;
    setStatus('saving');
    setMessage('Registrando regra versionada…');
    try {
      const isoConsulted = new Date(consultedAt || Date.now()).toISOString();
      const created = await api.createKnowledgeRule(active, {
        ruleRef: ruleRef.trim(),
        sourceKind,
        sourceRef: sourceRef.trim() || null,
        consultedAt: isoConsulted,
        scope: { marketplace: [active.marketplaceId] },
        status: ruleStatus,
        summary: summary.trim(),
        affectedDecisions: affectedDecisions.split(',').map((item) => item.trim()).filter(Boolean),
      });
      setRuleRef('');
      setSourceRef('');
      setSummary('');
      setAffectedDecisions('');
      setMessage(`Regra ${created.ruleRef} (rev ${created.revision}) registrada; nenhuma ação externa foi feita.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível registrar a regra.');
    }
  }

  async function submitRevision(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canOperate || !revising || !revSummary.trim()) return;
    setStatus('saving');
    setMessage('Salvando revisão da regra…');
    try {
      const revised = await api.reviseKnowledgeRule(active, revising.id, {
        expectedRevision: revising.revision,
        sourceKind: (revising.sourceKind as 'official' | 'business' | 'inference') || 'official',
        sourceRef: revising.sourceRef,
        consultedAt: new Date().toISOString(),
        scope: revising.scope,
        status: revStatus,
        summary: revSummary.trim(),
        supportRefs: revising.supportRefs,
        affectedDecisions: revising.affectedDecisions,
      });
      setRevising(null);
      setRevSummary('');
      setMessage(revised.reassessmentRequired ? `Revisão ${revised.revision} salva. Reavaliação necessária nas decisões afetadas.` : `Revisão ${revised.revision} salva.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível revisar a regra.');
    }
  }

  async function retireRule(rule: KnowledgeRule) {
    if (!active || !canOperate) return;
    setStatus('saving');
    setMessage(`Aposentando regra ${rule.ruleRef}…`);
    try {
      await api.retireKnowledgeRule(active, rule.id, rule.revision);
      setMessage(`Regra ${rule.ruleRef} aposentada.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível aposentar a regra.');
    }
  }

  return (
    <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
      <div className="panel-heading">
        <div>
          <h2>Base de conhecimento e regras</h2>
          <p className="muted">Regras oficiais, premissas e inferências versionadas por contexto. Regras marcadas como conflituosas ou desatualizadas bloqueiam conclusões cegas no diagnóstico.</p>
        </div>
        <button className="button button-subtle" onClick={() => void load()} disabled={!connected || status === 'loading' || status === 'saving'}>
          Atualizar regras
        </button>
      </div>
      {!connected ? (
        <StateView state="empty">Conecte uma chave de acesso para consultar regras persistidas.</StateView>
      ) : (
        <div className="stack">
          <div className="filter-row">
            <label>
              Filtrar por status
              <select value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); void load(e.target.value); }}>
                <option value="">Todos</option>
                {Object.entries(statusLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </select>
            </label>
          </div>
          {rules.length === 0 ? (
            <StateView state="empty">Nenhuma regra cadastrada neste filtro.</StateView>
          ) : (
            <ul className="queue-list">
              {rules.map((rule) => (
                <li key={`${rule.id}-${rule.revision}`}>
                  <span>
                    <strong>{rule.ruleRef}</strong> · rev {rule.revision} ({rule.sourceKind})
                    <br />
                    <span>{rule.summary}</span>
                    <br />
                    <span className="muted">
                      {rule.sourceRef ? `Fonte: ${rule.sourceRef} · ` : ''}
                      {rule.affectedDecisions.length ? `Decisões: ${rule.affectedDecisions.join(', ')}` : 'Sem decisões vinculadas'}
                    </span>
                    {rule.reassessmentRequired && <><br /><strong className="error-text">Reavaliação pendente para decisões impactadas</strong></>}
                  </span>
                  <span className="button-row">
                    <span className={`status-chip ${statusClass(rule.status)}`}>{statusLabels[rule.status] ?? rule.status}</span>
                    {canOperate && rule.status !== 'retired' && (
                      <>
                        <button type="button" className="button button-subtle" onClick={() => { setRevising(rule); setRevSummary(rule.summary); setRevStatus((rule.status as 'draft' | 'reviewed' | 'stale' | 'conflicting') || 'reviewed'); }}>
                          Revisar
                        </button>
                        <button type="button" className="button button-subtle" onClick={() => void retireRule(rule)} disabled={status === 'saving'}>
                          Aposentar
                        </button>
                      </>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          )}

          {revising && canOperate && (
            <form className="panel form-grid" onSubmit={(e) => void submitRevision(e)}>
              <h3>Revisar {revising.ruleRef} (rev atual {revising.revision})</h3>
              <label>
                Novo status
                <select value={revStatus} onChange={(e) => setRevStatus(e.target.value as typeof revStatus)}>
                  <option value="draft">Rascunho</option>
                  <option value="reviewed">Revisada</option>
                  <option value="stale">Desatualizada</option>
                  <option value="conflicting">Conflitante</option>
                </select>
              </label>
              <label>
                Resumo revisado
                <textarea rows={3} value={revSummary} onChange={(e) => setRevSummary(e.target.value)} required />
              </label>
              <div className="button-row">
                <button className="button button-primary" disabled={status === 'saving'}>Salvar revisão</button>
                <button type="button" className="button button-subtle" onClick={() => setRevising(null)}>Cancelar</button>
              </div>
            </form>
          )}

          {canOperate && (
            <form className="form-grid" onSubmit={(e) => void createRule(e)}>
              <h3>Registrar nova regra</h3>
              <div className="two-column">
                <label>Referência da regra<input value={ruleRef} onChange={(e) => setRuleRef(e.target.value)} placeholder="ex.: amazon.fba.prep_fee" required disabled={status === 'saving'} /></label>
                <label>
                  Origem
                  <select value={sourceKind} onChange={(e) => setSourceKind(e.target.value as typeof sourceKind)} disabled={status === 'saving'}>
                    <option value="official">Oficial (Seller Central / SP-API)</option>
                    <option value="business">Regra de negócio do cliente</option>
                    <option value="inference">Inferência operacional</option>
                  </select>
                </label>
                <label>Referência da fonte (opcional)<input value={sourceRef} onChange={(e) => setSourceRef(e.target.value)} placeholder="URL ou documento" disabled={status === 'saving'} /></label>
                <label>Consultada em<input type="datetime-local" value={consultedAt} onChange={(e) => setConsultedAt(e.target.value)} required disabled={status === 'saving'} /></label>
                <label>
                  Status inicial
                  <select value={ruleStatus} onChange={(e) => setRuleStatus(e.target.value as typeof ruleStatus)} disabled={status === 'saving'}>
                    <option value="reviewed">Revisada</option>
                    <option value="draft">Rascunho</option>
                    <option value="stale">Desatualizada</option>
                    <option value="conflicting">Conflitante</option>
                  </select>
                </label>
                <label>Decisões afetadas (opcional, vírgula)<input value={affectedDecisions} onChange={(e) => setAffectedDecisions(e.target.value)} placeholder="listing, pricing" disabled={status === 'saving'} /></label>
              </div>
              <label>Resumo da regra<textarea rows={2} value={summary} onChange={(e) => setSummary(e.target.value)} required disabled={status === 'saving'} /></label>
              <button className="button button-primary" disabled={status === 'saving' || !ruleRef.trim() || !summary.trim()}>
                {status === 'saving' ? 'Registrando…' : 'Cadastrar regra'}
              </button>
            </form>
          )}
          {message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}
        </div>
      )}
    </section>
  );
}
