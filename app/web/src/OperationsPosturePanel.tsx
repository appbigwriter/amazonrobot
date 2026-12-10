import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { DeploymentPreflight, OpsIncident, OpsPosture, OpsRestoreGate } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function OperationsPosturePanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [posture, setPosture] = useState<OpsPosture | null>(null);
  const [preflight, setPreflight] = useState<DeploymentPreflight | null>(null);
  const [incidents, setIncidents] = useState<OpsIncident[]>([]);
  const [restoreGates, setRestoreGates] = useState<OpsRestoreGate[]>([]);
  const [incidentId, setIncidentId] = useState('inc-ops-001');
  const [severity, setSeverity] = useState<'critical' | 'high' | 'normal' | 'low'>('normal');
  const [source, setSource] = useState<'application' | 'queue' | 'storage' | 'connector' | 'account' | 'unknown'>('connector');
  const [summary, setSummary] = useState('Latência elevada ao consultar SP-API read-only.');
  const [backupRef, setBackupRef] = useState('bk-2026-12-10');
  const [externalKnown, setExternalKnown] = useState(true);
  const [sweepInfo, setSweepInfo] = useState<string>('');
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));
  const canApprove = Boolean(connected && active && (active.permission === 'approve' || active.permission === 'admin'));
  const canAdmin = Boolean(connected && active && active.permission === 'admin');
  const scopeKey = active ? contextKey(active) : '';

  async function load() {
    if (!active || !connected) return;
    setStatus('loading');
    try {
      const [p, hist, readiness] = await Promise.all([api.opsPosture(active), api.opsIncidentsAndGates(active).catch(() => ({ incidents: [], restoreGates: [] })), api.opsPreflight(active).catch(() => null)]);
      setPosture(p);
      setPreflight(readiness);
      setIncidents(hist.incidents);
      setRestoreGates(hist.restoreGates);
      setStatus('idle');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar postura operacional.');
    }
  }

  useEffect(() => {
    setPosture(null);
    setPreflight(null);
    setIncidents([]);
    setRestoreGates([]);
    setSweepInfo('');
    setMessage('');
    void load();
  }, [scopeKey, connected]);

  async function triageIncident(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate || !incidentId.trim()) return;
    setStatus('saving');
    try {
      const res = await api.triageOpsIncident(active, { incidentId: incidentId.trim(), observedAt: new Date().toISOString(), severity, source, summary: summary.trim(), evidenceRefs: ['ev-ops-log'] });
      setMessage(`Incidente triado: ${String(res.status)} · rota ${String(res.route)}.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha na triagem do incidente.');
    }
  }

  async function runRestoreGate(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canApprove || !backupRef.trim()) return;
    setStatus('saving');
    try {
      const res = await api.evaluateOpsRestoreGate(active, { backupRef: backupRef.trim(), backupStatus: 'validated', restoreStatus: 'consistent', externalStateKnown: externalKnown, auditPreserved: true });
      setMessage(`Gate de restore avaliado: ${String(res.status)}.`);
      await load();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao avaliar gate de restore.');
    }
  }

  async function runRetentionSweep(dryRun: boolean) {
    if (!active || !canAdmin) return;
    setStatus('saving');
    try {
      const res = await api.sweepOpsRetention(active, dryRun);
      setSweepInfo(`Retenção (${dryRun ? 'simulação' : 'limpeza'}): ${String(res.expired_exports_found ?? 0)} exportação(ões) expirada(s), audit_events preservados.`);
      setStatus('idle');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao executar política de retenção.');
    }
  }

  return (
    <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
      <div className="panel-heading">
        <div>
          <h2>Operação, incidentes, backup/restore e retenção</h2>
          <p className="muted">Postura de hardening local, triagem contextual de incidentes, gate de restauração fail-closed e limpeza segura de exportações expiradas.</p>
        </div>
        <button className="button button-subtle" onClick={() => void load()} disabled={!connected || status === 'loading'}>Atualizar</button>
      </div>
      {!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar operação e segurança.</StateView> : (
        <div className="stack">
          {posture && (
            <div className="cards-grid">
              <article className="metric-card"><span>Segredos</span><strong>{posture.secretProvider}</strong><small>{posture.pendingInfraItems.includes('external_secret_manager_not_configured') ? 'Cofre externo pendente' : 'Provedor configurado'}</small></article>
              <article className="metric-card"><span>Script backup/restore</span><strong>{posture.backupRestoreScriptReady ? 'Pronto' : 'Ausente'}</strong><small>scripts/ops_backup_restore.ps1</small></article>
              <article className="metric-card"><span>Checklist A11y</span><strong>{posture.a11yManualChecklistReady ? 'Documentado' : 'Ausente'}</strong><small>NVDA / VoiceOver</small></article>
              <article className="metric-card"><span>Worker</span><strong>{posture.workerDaemonReady ? (posture.workerHeartbeatFresh ? 'Ativo' : posture.workerHeartbeatExists ? 'Heartbeat obsoleto' : 'Aguardando heartbeat') : 'Ausente'}</strong><small>{posture.agentLlmEnabled ? 'LLM opt-in ativo' : 'Modo determinístico'}</small></article>
              <article className="metric-card"><span>Tarifa LLM</span><strong>{posture.llmCostPricingConfigured ? 'Configurada' : 'Desconhecida'}</strong><small>{posture.agentLlmEnabled ? 'Ledger monetário disponível' : 'LLM não habilitado'}</small></article>
              <article className="metric-card"><span>RLS + Quarentena</span><strong>{posture.rlsIsolationEnforced && posture.quarantineDownloadBlocked ? 'Ativos' : 'Parcial'}</strong><small>Download em quarentena bloqueado</small></article>
            </div>
          )}
          {preflight && <article className={`state ${preflight.status === 'ready_controlled_write' ? 'state-pending' : preflight.status === 'ready_read_only' ? 'state-stale' : 'state-error'}`} aria-label="Preflight de implantação">
            <strong>Preflight do ambiente: {preflight.status}</strong>
            <p className="muted">Segredos expostos pela resposta: {preflight.secretsExposed ? 'sim — investigar imediatamente' : 'não'}.</p>
            <p className="muted">LLM: {preflight.llmEnabledByPolicy ? (preflight.llmConfigured ? 'chave disponível' : 'habilitado, chave ausente') : 'não habilitado'} · tarifas: {preflight.llmCostPricingConfigured ? 'configuradas' : 'desconhecidas'}.</p>
            {Object.keys(preflight.capabilities).length > 0 && <p className="muted">Capacidades Amazon: {Object.entries(preflight.capabilities).map(([name, capability]) => `${name}=${capability.status}`).join(' · ')}</p>}
            {(preflight.missingRead.length > 0 || preflight.missingWrite.length > 0 || preflight.missingAuthority.length > 0) && <p className="muted">Variáveis ausentes: {[...preflight.missingRead, ...preflight.missingWrite, ...preflight.missingAuthority].join(' · ')}</p>}
            {preflight.nextActions.length > 0 && <p className="muted">Próximas ações: {preflight.nextActions.join(' · ')}</p>}
          </article>}

          {canOperate && (
            <form className="panel form-grid" onSubmit={(e) => void triageIncident(e)}>
              <h3>Triagem de incidente operacional</h3>
              <div className="two-column">
                <label>ID do incidente<input value={incidentId} onChange={(e) => setIncidentId(e.target.value)} required /></label>
                <label>Severidade<select value={severity} onChange={(e) => setSeverity(e.target.value as typeof severity)}><option value="normal">Normal</option><option value="high">Alta</option><option value="critical">Crítica</option><option value="low">Baixa</option></select></label>
                <label>Origem<select value={source} onChange={(e) => setSource(e.target.value as typeof source)}><option value="connector">Conector</option><option value="queue">Fila</option><option value="storage">Banco/Storage</option><option value="application">Aplicação</option><option value="account">Conta</option><option value="unknown">Desconhecida</option></select></label>
              </div>
              <label>Resumo<input value={summary} onChange={(e) => setSummary(e.target.value)} required /></label>
              <button className="button button-subtle" disabled={status === 'saving'}>Registrar triagem</button>
            </form>
          )}

          {canApprove && (
            <form className="panel form-grid" onSubmit={(e) => void runRestoreGate(e)}>
              <h3>Gate de liberação pós-restore</h3>
              <div className="two-column">
                <label>Referência do backup<input value={backupRef} onChange={(e) => setBackupRef(e.target.value)} required /></label>
                <label className="inline-check"><input type="checkbox" checked={externalKnown} onChange={(e) => setExternalKnown(e.target.checked)} /> Estado externo reconciliado e conhecido</label>
              </div>
              <button className="button button-subtle" disabled={status === 'saving'}>Avaliar restore gate</button>
            </form>
          )}

          {canAdmin && (
            <div className="button-row">
              <button type="button" className="button button-subtle" disabled={status === 'saving'} onClick={() => void runRetentionSweep(true)}>Simular limpeza de retenção</button>
              <button type="button" className="button button-subtle" disabled={status === 'saving'} onClick={() => void runRetentionSweep(false)}>Limpar exportações expiradas</button>
            </div>
          )}
          {sweepInfo && <p className="connection-notice" role="status">{sweepInfo}</p>}
          {incidents.length > 0 && <p className="muted">Incidentes registrados no contexto: {incidents.length}</p>}
          {restoreGates.length > 0 && <p className="muted">Avaliações de restore registradas: {restoreGates.length}</p>}
          {message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}
        </div>
      )}
    </section>
  );
}
