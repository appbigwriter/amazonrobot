import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { CommercialChangeResult, EconomicInputs, EconomicSnapshot, OfferReadinessResult, PricingScenariosResult } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext, ProductRow } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { economicsStatusClass, economicsStatusLabel } from '../../ui/economics';

const emptyInputs = (currency: 'USD' | 'BRL'): EconomicInputs => ({ price: '', unitCost: '', fees: '', shipping: '', taxes: '', packaging: '', currency, observedOn: '', unit: 'per_item' });
const display = (value: string | null, currency: string) => value == null ? 'Indisponível' : `${value} ${currency}`;

export function EconomicPanel({ active, products, api, connected, onReload }: { active: OperationContext | null; products: ProductRow[]; api: ApiClient; connected: boolean; onReload: () => void }) {
  const [productId, setProductId] = useState('');
  const [inputs, setInputs] = useState<EconomicInputs>(() => emptyInputs(active?.currency === 'USD' ? 'USD' : 'BRL'));
  const [snapshot, setSnapshot] = useState<EconomicSnapshot | null>(null);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'forbidden' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [region, setRegion] = useState('US');
  const [offerReadiness, setOfferReadiness] = useState<OfferReadinessResult | null>(null);
  const [scenarioPriceA, setScenarioPriceA] = useState('49.90');
  const [scenarioPriceB, setScenarioPriceB] = useState('54.90');
  const [scenariosResult, setScenariosResult] = useState<PricingScenariosResult | null>(null);
  const [proposedPrice, setProposedPrice] = useState('');
  const [effectiveFrom, setEffectiveFrom] = useState('2026-12-15');
  const [effectiveUntil, setEffectiveUntil] = useState('2026-12-31');
  const [verificationPlan, setVerificationPlan] = useState('Verificar Buy Box em 24h, Checar margem apos taxas');
  const [commercialChange, setCommercialChange] = useState<CommercialChangeResult | null>(null);
  const resultRef = useRef<HTMLDivElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const requestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const contextCurrency = active?.currency === 'USD' || active?.currency === 'BRL' ? active.currency : null;
  const scopeKey = active ? contextKey(active) : '';
  const canWrite = Boolean(connected && active && contextCurrency && (active.permission === 'operate' || active.permission === 'admin'));
  useEffect(() => { requestRef.current += 1; const currency = active?.currency === 'USD' ? 'USD' : 'BRL'; setInputs(emptyInputs(currency)); setSnapshot(null); setMessage(''); setStatus('idle'); if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [scopeKey, active?.currency, connected]);
  useEffect(() => { requestRef.current += 1; setSnapshot(null); setOfferReadiness(null); setScenariosResult(null); setCommercialChange(null); setInputs((current) => emptyInputs(current.currency)); setMessage(productId ? 'Custos não são transferidos entre produtos; informe-os novamente.' : ''); }, [productId]);
  useEffect(() => { if (snapshot && status === 'idle') resultRef.current?.focus(); else if (status === 'error' || status === 'forbidden' || (status === 'idle' && message && !snapshot)) messageRef.current?.focus(); }, [snapshot, status, message]);
  function update(field: keyof EconomicInputs, value: string) { setInputs((current) => ({ ...current, [field]: value })); setSnapshot(null); }
  function errorMessage(failure: unknown, fallback: string) { if (!(failure instanceof ApiError)) return fallback; if (failure.status === 403) return 'Sem permissão para consultar ou alterar esta estimativa.'; return failure.message; }
  async function loadLatest() { if (!active || !connected || !productId) return; const requestId = ++requestRef.current; setStatus('loading'); setMessage('Consultando última estimativa…'); try { const latest = await api.economics(active, productId); if (requestId !== requestRef.current) return; setSnapshot(latest); if (latest.inputs) setInputs(latest.inputs); setStatus('idle'); setMessage('Última estimativa carregada.'); } catch (failure) { if (requestId !== requestRef.current) return; if (failure instanceof ApiError && failure.status === 404) { setSnapshot(null); setStatus('idle'); setMessage('Nenhuma estimativa persistida para este produto.'); } else { setStatus(failure instanceof ApiError && failure.status === 403 ? 'forbidden' : 'error'); setMessage(errorMessage(failure, 'Não foi possível consultar a estimativa.')); } } }
  async function submit(event: React.FormEvent) { event.preventDefault(); if (!active || !canWrite || !productId) return; const decimalFields = [inputs.price, inputs.unitCost, inputs.fees, inputs.shipping, inputs.taxes, inputs.packaging]; if (decimalFields.some((value) => value.includes(','))) { setStatus('error'); setMessage('Use ponto como separador decimal, por exemplo 10.50. Nenhuma conversão foi feita.'); return; } const requestId = ++requestRef.current; setStatus('saving'); setMessage('Calculando com os custos informados…'); try { const next = await api.estimateEconomics(active, productId, inputs); if (requestId !== requestRef.current) return; setSnapshot(next); setStatus('idle'); setMessage('Estimativa registrada. Ela não representa lucro nem inicia Ads.'); onReload(); } catch (failure) { if (requestId !== requestRef.current) return; setStatus(failure instanceof ApiError && failure.status === 403 ? 'forbidden' : 'error'); setMessage(errorMessage(failure, 'Não foi possível calcular a estimativa.')); } }
  async function checkOfferReadiness() {
    if (!active || !connected || !productId || !region.trim()) return;
    setStatus('loading');
    try {
      const res = await api.offerReadiness(active, productId, region.trim());
      setOfferReadiness(res);
      setStatus('idle');
      setMessage(`Prontidão comercial (${res.region}): ${res.status}.`);
    } catch (failure) {
      setStatus(failure instanceof ApiError && failure.status === 403 ? 'forbidden' : 'error');
      setMessage(errorMessage(failure, 'Não foi possível consultar prontidão da oferta.'));
    }
  }
  async function compareScenarios(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canWrite || !productId) return;
    setStatus('saving');
    try {
      const res = await api.pricingScenarios(active, productId, {
        scenarios: [
          { name: 'Cenário A', price: scenarioPriceA.trim(), currency: inputs.currency },
          { name: 'Cenário B', price: scenarioPriceB.trim(), currency: inputs.currency },
        ],
        evidenceRefs: snapshot?.evidenceId ? [snapshot.evidenceId] : [],
        logisticsOptions: [{ channel: 'FBA' }, { channel: 'FBM' }],
      });
      setScenariosResult(res);
      setStatus('idle');
      setMessage(`Cenários comparados (${res.scenarios.length}).`);
      onReload();
    } catch (failure) {
      setStatus(failure instanceof ApiError && failure.status === 403 ? 'forbidden' : 'error');
      setMessage(errorMessage(failure, 'Não foi possível comparar cenários de preço.'));
    }
  }
  async function submitCommercialChange(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canWrite || !productId || !proposedPrice.trim()) return;
    const plan = verificationPlan.split(',').map((item) => item.trim()).filter(Boolean);
    if (!plan.length) return;
    setStatus('saving');
    try {
      const res = await api.prepareCommercialChange(active, productId, {
        proposedPrice: proposedPrice.trim(),
        effectiveFrom,
        effectiveUntil,
        verificationPlan: plan,
      });
      setCommercialChange(res);
      setStatus('idle');
      setMessage(`Mudança comercial preparada (${res.status}); nenhuma alteração externa foi executada.`);
      onReload();
    } catch (failure) {
      setStatus(failure instanceof ApiError && failure.status === 403 ? 'forbidden' : 'error');
      setMessage(errorMessage(failure, 'Não foi possível preparar a mudança comercial.'));
    }
  }
  const currency = snapshot?.inputs?.currency ?? inputs.currency;
  return <section className="panel" aria-busy={status === 'loading' || status === 'saving'}><div className="panel-heading"><div><h2>Oferta e finanças</h2><p className="muted">Informe todos os custos por unidade, mesmo quando forem zero. O resultado é uma estimativa dos custos declarados, não lucro.</p></div>{connected && snapshot && <span className={`status-chip ${economicsStatusClass(snapshot.status)}`}>{economicsStatusLabel(snapshot.status)}</span>}</div>{!connected && <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar custos.</StateView></div>}{connected && !contextCurrency && <div ref={messageRef} tabIndex={-1}><StateView state="forbidden">A moeda do contexto não é BRL ou USD; a estimativa está bloqueada para evitar conversão implícita.</StateView></div>}<div className="form-grid"><label>Produto<select value={productId} onChange={(event) => setProductId(event.target.value)} disabled={!connected || status === 'saving'} required><option value="">Selecione um produto</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name} · {product.sku}</option>)}</select></label><button type="button" className="button button-subtle" onClick={() => void loadLatest()} disabled={!connected || !productId || status === 'loading' || status === 'saving'}>{status === 'loading' ? 'Consultando…' : 'Consultar último cálculo'}</button></div><form className="form-grid" onSubmit={(event) => void submit(event)}><div className="two-column"><label>Preço por unidade<input value={inputs.price} onChange={(event) => update('price', event.target.value)} inputMode="decimal" required disabled={!canWrite || status === 'saving'} /></label><label>Custo unitário<input value={inputs.unitCost} onChange={(event) => update('unitCost', event.target.value)} inputMode="decimal" required disabled={!canWrite || status === 'saving'} /></label><label>Taxas<input value={inputs.fees} onChange={(event) => update('fees', event.target.value)} inputMode="decimal" required disabled={!canWrite || status === 'saving'} /></label><label>Frete<input value={inputs.shipping} onChange={(event) => update('shipping', event.target.value)} inputMode="decimal" required disabled={!canWrite || status === 'saving'} /></label><label>Impostos<input value={inputs.taxes} onChange={(event) => update('taxes', event.target.value)} inputMode="decimal" required disabled={!canWrite || status === 'saving'} /></label><label>Embalagem<input value={inputs.packaging} onChange={(event) => update('packaging', event.target.value)} inputMode="decimal" required disabled={!canWrite || status === 'saving'} /></label><label>Moeda do contexto<select value={inputs.currency} disabled><option value={inputs.currency}>{inputs.currency}</option></select></label><label>Observado em<input type="date" value={inputs.observedOn} onChange={(event) => update('observedOn', event.target.value)} required disabled={!canWrite || status === 'saving'} /></label></div><p className="muted">Unidade: por item · moeda contextual: {inputs.currency}. Não há conversão automática.</p><button className="button button-primary" disabled={!canWrite || !productId || status === 'saving'}>{status === 'saving' ? 'Calculando…' : 'Calcular estimativa'}</button></form>{connected && message && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role={status === 'error' || status === 'forbidden' ? 'alert' : 'status'}>{message}</p></div>}{connected && status === 'forbidden' && <div ref={messageRef} tabIndex={-1}><StateView state="forbidden">{message}</StateView></div>}{connected && status === 'error' && <div ref={messageRef} tabIndex={-1}><div className="state state-error" role="alert">{message}</div></div>}{connected && snapshot && <div ref={resultRef} tabIndex={-1} className="stack" style={{ marginTop: 18 }} aria-live="polite" aria-label="Resultado econômico"><div className="state state-stale">Estimativa baseada somente nos custos declarados. Não confirma margem real, lucro, início de Ads ou decisão comercial.</div><div className="cards-grid"><article className="metric-card"><span>Custo total informado</span><strong>{display(snapshot.result.totalReportedCost, currency)}</strong></article><article className="metric-card"><span>Contribuição por unidade</span><strong>{display(snapshot.result.unitContribution, currency)}</strong></article><article className="metric-card"><span>Contribuição percentual</span><strong>{snapshot.result.contributionPct ?? 'Indisponível'}{snapshot.result.contributionPct == null ? '' : '%'}</strong></article><article className="metric-card"><span>ACOS de equilíbrio estimado</span><strong>{snapshot.result.breakEvenAcosPct == null ? 'Indisponível' : `${snapshot.result.breakEvenAcosPct}%`}</strong></article></div><p className="muted">Unidade: por item · moeda: {currency}{snapshot.evidenceId ? ` · evidência ${snapshot.evidenceId}` : ''}</p>{snapshot.result.warnings.length > 0 && <StateView state="stale">Avisos: {snapshot.result.warnings.join(' · ')}</StateView>}</div>}
  {connected && productId && (
    <div className="stack" style={{ marginTop: 18 }}>
      <div className="panel stack">
        <h3>Prontidão da oferta por região</h3>
        <div className="filter-row">
          <label>Região / Mercado<input value={region} onChange={(e) => setRegion(e.target.value)} /></label>
          <button type="button" className="button button-subtle" onClick={() => void checkOfferReadiness()} disabled={status === 'loading'}>Consultar offer-readiness</button>
        </div>
        {offerReadiness && <pre className="dossier-json">{JSON.stringify(offerReadiness.raw, null, 2)}</pre>}
      </div>
      {canWrite && (
        <>
          <form className="panel form-grid" onSubmit={(e) => void compareScenarios(e)}>
            <h3>Comparar cenários de preço e logística</h3>
            <div className="two-column">
              <label>Preço Cenário A ({inputs.currency})<input value={scenarioPriceA} onChange={(e) => setScenarioPriceA(e.target.value)} inputMode="decimal" required /></label>
              <label>Preço Cenário B ({inputs.currency})<input value={scenarioPriceB} onChange={(e) => setScenarioPriceB(e.target.value)} inputMode="decimal" required /></label>
            </div>
            <button className="button button-subtle" disabled={status === 'saving'}>Comparar cenários</button>
            {scenariosResult && <pre className="dossier-json">{JSON.stringify(scenariosResult.raw, null, 2)}</pre>}
          </form>
          <form className="panel form-grid" onSubmit={(e) => void submitCommercialChange(e)}>
            <h3>Preparar proposta de mudança comercial</h3>
            <div className="two-column">
              <label>Preço proposto ({inputs.currency})<input value={proposedPrice} onChange={(e) => setProposedPrice(e.target.value)} inputMode="decimal" placeholder="ex.: 52.90" required /></label>
              <label>Plano de verificação (vírgula)<input value={verificationPlan} onChange={(e) => setVerificationPlan(e.target.value)} required /></label>
              <label>Vigência inicial<input type="date" value={effectiveFrom} onChange={(e) => setEffectiveFrom(e.target.value)} required /></label>
              <label>Vigência final<input type="date" value={effectiveUntil} onChange={(e) => setEffectiveUntil(e.target.value)} required /></label>
            </div>
            <button className="button button-primary" disabled={status === 'saving' || !proposedPrice.trim()}>Preparar mudança comercial</button>
            {commercialChange && <pre className="dossier-json">{JSON.stringify(commercialChange.raw, null, 2)}</pre>}
          </form>
        </>
      )}
    </div>
  )}
  </section>;
}
