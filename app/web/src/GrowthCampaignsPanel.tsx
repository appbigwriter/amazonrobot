import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { AdsExposureReportResult, BudgetEnvelope, BudgetReservation, LimitedTestResult } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext, ProductRow } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function GrowthCampaignsPanel({ active, products, api, connected }: { active: OperationContext | null; products: ProductRow[]; api: ApiClient; connected: boolean }) {
  const [envelopeRef, setEnvelopeRef] = useState('ads-envelope-main');
  const [periodStart, setPeriodStart] = useState('2026-12-01');
  const [periodEnd, setPeriodEnd] = useState('2026-12-31');
  const [envelope, setEnvelope] = useState<BudgetEnvelope | null>(null);
  const [reservations, setReservations] = useState<BudgetReservation[]>([]);
  const [modelRef, setModelRef] = useState('econ-model-v1');
  const [modelStatus, setModelStatus] = useState<'published' | 'estimated' | 'stale'>('published');
  const [obsSpend, setObsSpend] = useState('0.00');
  const [obsStatus, setObsStatus] = useState<'known' | 'estimated' | 'unknown'>('known');
  const [reserveAmount, setReserveAmount] = useState('25.00');
  const [reserveLimit, setReserveLimit] = useState('100.00');
  const [reserveRef, setReserveRef] = useState('res-001');

  const [productId, setProductId] = useState('');
  const [testId, setTestId] = useState('test-limited-1');
  const [region, setRegion] = useState('US');
  const [objective, setObjective] = useState('Validar CPC inicial controlado');
  const [duration, setDuration] = useState('7d');
  const [testResult, setTestResult] = useState<LimitedTestResult | null>(null);
  const [testHistory, setTestHistory] = useState<Array<Record<string, unknown>>>([]);
  const [evalSamples, setEvalSamples] = useState('120');
  const [evalEffect, setEvalEffect] = useState<'positive' | 'negative' | 'neutral'>('neutral');

  const [expReportId, setExpReportId] = useState('exp-rep-1');
  const [expReport, setExpReport] = useState<AdsExposureReportResult | null>(null);
  const [expHistory, setExpHistory] = useState<Array<Record<string, unknown>>>([]);

  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const scopeKey = active ? contextKey(active) : '';
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));

  useEffect(() => {
    setEnvelope(null);
    setReservations([]);
    setTestResult(null);
    setTestHistory([]);
    setExpReport(null);
    setExpHistory([]);
    setMessage('');
    setStatus('idle');
  }, [scopeKey, connected]);

  async function loadEnvelope() {
    if (!active || !connected) return;
    setStatus('loading');
    setMessage('');
    try {
      const [env, resList] = await Promise.all([
        api.budgetEnvelope(active, envelopeRef.trim(), periodStart, periodEnd, active.currency),
        api.budgetReservations(active, envelopeRef.trim(), periodStart, periodEnd, active.currency).catch(() => []),
      ]);
      setEnvelope(env);
      setReservations(resList);
      setStatus('idle');
      setMessage(`Envelope ${env.envelopeRef} carregado (v${env.version}).`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o envelope de orçamento.');
    }
  }

  async function linkModel(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate || !envelope) return;
    setStatus('saving');
    try {
      const updated = await api.setBudgetEconomicModel(active, envelopeRef.trim(), {
        periodStart,
        periodEnd,
        currency: active.currency,
        expectedVersion: envelope.version,
        modelRef: modelRef.trim(),
        status: modelStatus,
      });
      setEnvelope(updated);
      setStatus('idle');
      setMessage(`Modelo econômico ${modelRef} vinculado (investimento pronto: ${updated.investmentReady ? 'sim' : 'não'}).`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao vincular modelo econômico.');
    }
  }

  async function saveObservation(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate || !envelope) return;
    setStatus('saving');
    try {
      const updated = await api.updateBudgetObservation(active, envelopeRef.trim(), {
        periodStart,
        periodEnd,
        currency: active.currency,
        expectedVersion: envelope.version,
        observedSpend: obsStatus === 'unknown' ? null : obsSpend.trim(),
        observedSpendStatus: obsStatus,
        observedSpendAt: new Date().toISOString(),
        spendToleranceSeconds: 3600,
        nativeLimitVerified: false,
      });
      setEnvelope(updated);
      setStatus('idle');
      setMessage(`Observação atualizada (monitoramento: ${updated.monitoringStatus ?? 'registrado'}).`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao atualizar observação de gasto.');
    }
  }

  async function createReservation(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate) return;
    setStatus('saving');
    try {
      const created = await api.reserveBudget(active, envelopeRef.trim(), {
        periodStart,
        periodEnd,
        currency: active.currency,
        amount: reserveAmount.trim(),
        reservationRef: reserveRef.trim(),
        limitAmount: reserveLimit.trim(),
        policyRevision: 'policy-v1',
        observedSpend: obsStatus === 'unknown' ? null : obsSpend.trim(),
      });
      setReservations((c) => [...c, created]);
      setStatus('idle');
      setMessage(`Reserva ${created.reservationRef} (${created.status}) registrada sem mutação na Amazon.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível criar reserva de orçamento.');
    }
  }

  async function reconcileRes(item: BudgetReservation, outcome: 'confirmed' | 'released' | 'failed') {
    if (!active || !canOperate) return;
    setStatus('saving');
    try {
      const updated = await api.reconcileBudgetReservation(active, item.id, item.version, outcome, `ext-${item.reservationRef}`);
      setReservations((c) => c.map((r) => (r.id === updated.id ? updated : r)));
      setStatus('idle');
      setMessage(`Reserva ${updated.reservationRef} reconciliada: ${updated.status}.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível reconciliar a reserva.');
    }
  }

  async function runPrepareLimitedTest(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate || !productId) return;
    setStatus('saving');
    try {
      const res = await api.prepareLimitedTest(active, {
        productId,
        testId: testId.trim(),
        region: region.trim(),
        objective: objective.trim(),
        targeting: [{ keyword: 'exata_teste', match: 'exact' }],
        budget: { daily_limit: reserveAmount.trim(), currency: active.currency },
        duration: duration.trim(),
        stopRules: ['spend > limit', 'acos > break_even'],
      });
      setTestResult(res);
      setTestHistory(await api.limitedTestHistory(active, testId.trim()).catch(() => []));
      setStatus('idle');
      setMessage(`Teste limitado ${res.testId} preparado (${res.status}).`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar teste limitado.');
    }
  }

  async function runMonitorTest() {
    if (!active || !canOperate || !testId.trim()) return;
    setStatus('saving');
    try {
      const res = await api.monitorLimitedTest(active, testId.trim(), {
        currency: active.currency,
        observedSpend: obsSpend.trim(),
        observedAt: new Date().toISOString(),
        limit: reserveLimit.trim(),
        reserved: reserveAmount.trim(),
        toleranceSeconds: 3600,
        policyRevision: 'policy-v1',
        currentPolicyRevision: 'policy-v1',
        increase: '0',
      });
      setTestResult(res);
      setTestHistory(await api.limitedTestHistory(active, testId.trim()).catch(() => []));
      setStatus('idle');
      setMessage(`Monitoramento do teste ${testId}: ${res.status}.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao monitorar teste limitado.');
    }
  }

  async function runEvaluateTest() {
    if (!active || !canOperate || !testId.trim()) return;
    setStatus('saving');
    try {
      const res = await api.evaluateLimitedTest(active, testId.trim(), {
        version: 'v1',
        design: 'observational',
        minimumSamples: 50,
        sampleCount: Number(evalSamples) || 0,
        evidenceRefs: ['ev-ads-baseline'],
        observedEffect: evalEffect,
        decisionRules: [{ if: 'acos <= target', action: 'keep' }],
      });
      setTestResult(res);
      setTestHistory(await api.limitedTestHistory(active, testId.trim()).catch(() => []));
      setStatus('idle');
      setMessage(`Avaliação causal/observacional registrada: ${res.status}.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao avaliar teste limitado.');
    }
  }

  async function generateExposureReport(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate) return;
    setStatus('saving');
    try {
      const res = await api.reportAdsExposure(active, {
        reportId: expReportId.trim(),
        currency: active.currency,
        period: { from: periodStart, to: periodEnd },
        campaigns: [{ campaign_id: 'camp-demo-1', limit: reserveLimit.trim(), observed_spend: obsSpend.trim(), observed_status: obsStatus }],
      });
      setExpReport(res);
      setExpHistory(await api.adsExposureReportsHistory(active).catch(() => []));
      setStatus('idle');
      setMessage(`Relatório consolidado de exposição ${res.reportId}: ${res.status}.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao consolidar exposição de Ads.');
    }
  }

  return (
    <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
      <div className="panel-heading">
        <div>
          <h2>Governança de orçamento, testes limitados e histórico de Ads</h2>
          <p className="muted">Orçamento local com fail-closed, reservas versionadas, testes limitados e exposição consolidada sem mutação na Amazon Ads API.</p>
        </div>
        <span className="status-chip status-empty">Governança local</span>
      </div>

      {!connected ? (
        <StateView state="empty">Conecte uma chave de acesso para gerenciar orçamento e testes de Ads.</StateView>
      ) : (
        <div className="stack">
          <div className="panel stack">
            <h3>Envelope e reservas de orçamento</h3>
            <div className="two-column">
              <label>Envelope<input value={envelopeRef} onChange={(e) => setEnvelopeRef(e.target.value)} /></label>
              <label>Início<input type="date" value={periodStart} onChange={(e) => setPeriodStart(e.target.value)} /></label>
              <label>Fim<input type="date" value={periodEnd} onChange={(e) => setPeriodEnd(e.target.value)} /></label>
            </div>
            <button type="button" className="button button-subtle" onClick={() => void loadEnvelope()} disabled={status === 'loading'}>Consultar envelope e reservas</button>
            {envelope && (
              <div className="stack">
                <p><strong>Versão:</strong> {envelope.version} · <strong>Status:</strong> {envelope.status} · <strong>Pronto p/ investir:</strong> {envelope.investmentReady ? 'sim' : 'não'} · <strong>Bloqueio de aumento:</strong> {envelope.increaseBlocked ? 'ativo' : 'não'}</p>
                <form className="two-column" onSubmit={(e) => void linkModel(e)}>
                  <label>Modelo econômico<input value={modelRef} onChange={(e) => setModelRef(e.target.value)} /></label>
                  <label>Status modelo<select value={modelStatus} onChange={(e) => setModelStatus(e.target.value as typeof modelStatus)}><option value="published">Publicado</option><option value="estimated">Estimado</option><option value="stale">Desatualizado</option></select></label>
                  <button className="button button-subtle" disabled={!canOperate || status === 'saving'}>Vincular modelo</button>
                </form>
                <form className="two-column" onSubmit={(e) => void saveObservation(e)}>
                  <label>Gasto observado<input value={obsSpend} onChange={(e) => setObsSpend(e.target.value)} inputMode="decimal" /></label>
                  <label>Status gasto<select value={obsStatus} onChange={(e) => setObsStatus(e.target.value as typeof obsStatus)}><option value="known">Conhecido</option><option value="estimated">Estimado</option><option value="unknown">Desconhecido</option></select></label>
                  <button className="button button-subtle" disabled={!canOperate || status === 'saving'}>Atualizar observação</button>
                </form>
              </div>
            )}
            {canOperate && (
              <form className="two-column" onSubmit={(e) => void createReservation(e)}>
                <label>Ref reserva<input value={reserveRef} onChange={(e) => setReserveRef(e.target.value)} required /></label>
                <label>Valor reserva<input value={reserveAmount} onChange={(e) => setReserveAmount(e.target.value)} inputMode="decimal" required /></label>
                <label>Limite teto<input value={reserveLimit} onChange={(e) => setReserveLimit(e.target.value)} inputMode="decimal" required /></label>
                <button className="button button-primary" disabled={status === 'saving'}>Reservar orçamento</button>
              </form>
            )}
            {reservations.length > 0 && (
              <ul className="queue-list">
                {reservations.map((res) => (
                  <li key={res.id}>
                    <span><strong>{res.reservationRef}</strong> · {res.amount} {res.currency} · {res.status} (v{res.version})</span>
                    {canOperate && res.status === 'reserved' && (
                      <span className="button-row">
                        <button type="button" className="button button-subtle" onClick={() => void reconcileRes(res, 'confirmed')}>Confirmar</button>
                        <button type="button" className="button button-subtle" onClick={() => void reconcileRes(res, 'released')}>Liberar</button>
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="panel stack">
            <h3>Testes limitados de Ads</h3>
            <form className="form-grid" onSubmit={(e) => void runPrepareLimitedTest(e)}>
              <div className="two-column">
                <label>Produto<select value={productId} onChange={(e) => setProductId(e.target.value)} required><option value="">Selecione</option>{products.map((p) => <option key={p.id} value={p.id}>{p.name} · {p.sku}</option>)}</select></label>
                <label>ID do teste<input value={testId} onChange={(e) => setTestId(e.target.value)} required /></label>
                <label>Região<input value={region} onChange={(e) => setRegion(e.target.value)} required /></label>
                <label>Duração<input value={duration} onChange={(e) => setDuration(e.target.value)} required /></label>
              </div>
              <label>Objetivo e stop rules<input value={objective} onChange={(e) => setObjective(e.target.value)} required /></label>
              <div className="button-row">
                <button className="button button-primary" disabled={!canOperate || !productId || status === 'saving'}>Preparar teste limitado</button>
                <button type="button" className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void runMonitorTest()}>Monitorar limite</button>
                <button type="button" className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void runEvaluateTest()}>Avaliar resultado</button>
              </div>
              <div className="two-column">
                <label>Amostras (avaliação)<input value={evalSamples} onChange={(e) => setEvalSamples(e.target.value)} inputMode="numeric" /></label>
                <label>Efeito observado<select value={evalEffect} onChange={(e) => setEvalEffect(e.target.value as typeof evalEffect)}><option value="positive">Positivo</option><option value="neutral">Neutro</option><option value="negative">Negativo</option></select></label>
              </div>
            </form>
            {testResult && <pre className="dossier-json">{JSON.stringify(testResult.raw, null, 2)}</pre>}
            {testHistory.length > 0 && <p className="muted">Eventos no histórico do teste: {testHistory.length}</p>}
          </div>

          <div className="panel stack">
            <h3>Relatório consolidado e histórico de exposição</h3>
            <form className="filter-row" onSubmit={(e) => void generateExposureReport(e)}>
              <label>ID do relatório<input value={expReportId} onChange={(e) => setExpReportId(e.target.value)} required /></label>
              <button className="button button-primary" disabled={!canOperate || status === 'saving'}>Gerar relatório de exposição</button>
            </form>
            {expReport && <p className="muted">Relatório {expReport.reportId} · status: {expReport.status} · cobertura: {expReport.coverage}</p>}
            {expHistory.length > 0 && <p className="muted">Histórico de relatórios de exposição: {expHistory.length}</p>}
          </div>

          {message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}
        </div>
      )}
    </section>
  );
}
