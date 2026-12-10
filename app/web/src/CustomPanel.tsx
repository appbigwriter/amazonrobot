import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { CustomProposal, CustomReadinessResult } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext, ProductRow } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function CustomPanel({ active, products, api, connected, onReload }: { active: OperationContext | null; products: ProductRow[]; api: ApiClient; connected: boolean; onReload?: () => void }) {
  const [productId, setProductId] = useState('');
  const [personalizationNeed, setPersonalizationNeed] = useState(true);
  const [regionalAvailability, setRegionalAvailability] = useState<'available' | 'unavailable' | 'unknown'>('available');
  const [productSuitability, setProductSuitability] = useState<'suitable' | 'conditional' | 'unsuitable' | 'unknown'>('conditional');
  const [readinessResult, setReadinessResult] = useState<CustomReadinessResult | null>(null);
  const [readinessHistory, setReadinessHistory] = useState<Array<Record<string, unknown>>>([]);

  const [proposalId, setProposalId] = useState('custom-prop-1');
  const [modelVersion, setModelVersion] = useState('m1');
  const [ruleVersion, setRuleVersion] = useState('r1');
  const [productionHandoff, setProductionHandoff] = useState('Gravação a laser após aprovação do pedido');
  const [costsValidated, setCostsValidated] = useState(true);
  const [logisticsValidated, setLogisticsValidated] = useState(true);
  const [costRefs, setCostRefs] = useState('');
  const [logisticsRefs, setLogisticsRefs] = useState('');
  const [currentProposal, setCurrentProposal] = useState<CustomProposal | null>(null);
  const [authRef, setAuthRef] = useState('auth-custom-1');
  const [correlationId, setCorrelationId] = useState('corr-custom-1');
  const [proposalHistory, setProposalHistory] = useState<Array<Record<string, unknown>>>([]);
  const [previewText, setPreviewText] = useState('Nome Personalizado');
  const [previewColor, setPreviewColor] = useState('#10243a');
  const [previewFont, setPreviewFont] = useState('sans-serif');
  const [previewPlacement, setPreviewPlacement] = useState('Centro frontal');
  const [previewPriceDelta, setPreviewPriceDelta] = useState('15.00');

  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const scopeKey = active ? contextKey(active) : '';
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));
  const canApprove = Boolean(connected && active && (active.permission === 'approve' || active.permission === 'admin'));

  useEffect(() => {
    setProductId('');
    setReadinessResult(null);
    setReadinessHistory([]);
    setCurrentProposal(null);
    setProposalHistory([]);
    setMessage('');
    setStatus('idle');
  }, [scopeKey, connected]);

  async function evaluateReadiness(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canOperate || !productId) return;
    setStatus('saving');
    setMessage('Avaliando prontidão de personalização…');
    try {
      const res = await api.customReadiness(active, productId, {
        personalizationNeed,
        regionalAvailability,
        productSuitability,
        eligibility: { category_custom_enabled: regionalAvailability === 'available' },
        alternatives: regionalAvailability === 'unavailable' ? ['bundle_padrao'] : [],
      });
      setReadinessResult(res);
      const history = await api.customReadinessHistory(active, productId).catch(() => []);
      setReadinessHistory(history);
      setStatus('idle');
      setMessage(`Prontidão Custom avaliada: ${res.status}.`);
      onReload?.();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível avaliar a prontidão de personalização.');
    }
  }

  async function loadReadinessHistory() {
    if (!active || !connected || !productId) return;
    setStatus('loading');
    try {
      setReadinessHistory(await api.customReadinessHistory(active, productId));
      setStatus('idle');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar histórico de prontidão.');
    }
  }

  async function createProposal(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canOperate || !productId || !proposalId.trim()) return;
    setStatus('saving');
    setMessage('Preparando proposta Custom versionada…');
    try {
      const created = await api.createCustomProposal(active, productId, {
        proposalId: proposalId.trim(),
        modelVersion: modelVersion.trim(),
        options: [
          { type: 'text', label: 'Nome personalizado', max_chars: 24, placement: previewPlacement },
          { type: 'color', label: 'Cor', values: [previewColor], price_delta: previewPriceDelta },
          { type: 'font', label: 'Fonte', value: previewFont },
        ],
        pricingRules: [{ type: 'flat_markup', amount: previewPriceDelta }],
        productionHandoff: productionHandoff.trim(),
        captured: { fields: ['customer_text'], text: previewText, color: previewColor, font: previewFont, placement: previewPlacement },
        production: { process: 'laser_engraving', sla_hours: 48, text: previewText, color: previewColor, font: previewFont, placement: previewPlacement },
        costsValidated,
        logisticsValidated,
        costEvidenceRefs: costRefs.split(',').map((item) => item.trim()).filter(Boolean),
        logisticsEvidenceRefs: logisticsRefs.split(',').map((item) => item.trim()).filter(Boolean),
        ruleVersion: ruleVersion.trim() || null,
      });
      setCurrentProposal(created);
      setProposalHistory(await api.customProposalHistory(active, productId, created.proposalId).catch(() => []));
      setStatus('idle');
      setMessage(`Proposta Custom ${created.proposalId} (rev ${created.revision}) salva com status ${created.status}.`);
      onReload?.();
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível criar proposta Custom.');
    }
  }

  async function reviseProposal() {
    if (!active || !canOperate || !productId || !currentProposal) return;
    setStatus('saving');
    setMessage('Registrando nova revisão da proposta Custom…');
    try {
      const next = await api.reviseCustomProposal(active, productId, currentProposal.proposalId, {
        expectedRevision: currentProposal.revision,
        productionSpec: { process: 'laser_engraving', sla_hours: 24, handoff: productionHandoff.trim() },
        ruleVersion: ruleVersion.trim() || null,
      });
      setCurrentProposal(next);
      setProposalHistory(await api.customProposalHistory(active, productId, next.proposalId).catch(() => []));
      setStatus('idle');
      setMessage(`Revisão ${next.revision} registrada (${next.status}).`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível revisar proposta Custom.');
    }
  }

  async function approveProposal() {
    if (!active || !canApprove || !productId || !currentProposal || !authRef.trim()) return;
    setStatus('saving');
    setMessage('Registrando aprovação da proposta Custom…');
    try {
      const approved = await api.approveCustomProposal(active, productId, currentProposal.proposalId, currentProposal.revision, authRef.trim());
      setCurrentProposal(approved);
      setProposalHistory(await api.customProposalHistory(active, productId, approved.proposalId).catch(() => []));
      setStatus('idle');
      setMessage(`Proposta ${approved.proposalId} aprovada na revisão ${approved.revision}.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível aprovar proposta Custom.');
    }
  }

  async function checkActivation() {
    if (!active || !canOperate || !productId || !currentProposal) return;
    setStatus('saving');
    setMessage('Executando verification gate pré-ativação…');
    try {
      const checked = await api.checkCustomActivation(active, productId, currentProposal.proposalId, {
        authorizationRef: authRef.trim(),
        correlationId: correlationId.trim(),
        currentModelVersion: modelVersion.trim(),
        currentRuleVersion: ruleVersion.trim() || null,
      });
      setCurrentProposal(checked);
      setProposalHistory(await api.customProposalHistory(active, productId, checked.proposalId).catch(() => []));
      setStatus('idle');
      setMessage(`Gate de ativação avaliado: ${checked.status}. Nenhuma ativação externa automática foi feita.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Bloqueio ou erro no gate de ativação.');
    }
  }

  return (
    <section className="panel" aria-busy={status === 'loading' || status === 'saving'}>
      <div className="panel-heading">
        <div>
          <h2>Estúdio e governança Amazon Custom</h2>
          <p className="muted">Avalia elegibilidade, prepara proposta versionada, exige aprovação e verifica consistência antes de qualquer ativação assistida.</p>
        </div>
        <span className="status-chip status-empty">Sem ativação automática</span>
      </div>

      {!connected ? (
        <StateView state="empty">Conecte uma chave de acesso para gerenciar personalização Custom.</StateView>
      ) : (
        <div className="stack">
          <label>
            Produto alvo
            <select value={productId} onChange={(e) => setProductId(e.target.value)}>
              <option value="">Selecione um produto</option>
              {products.map((p) => <option key={p.id} value={p.id}>{p.name} · {p.sku}</option>)}
            </select>
          </label>

          {productId && (
            <>
              <form className="panel form-grid" onSubmit={(e) => void evaluateReadiness(e)}>
                <h3>1. Avaliar prontidão e alternativas Custom</h3>
                <div className="two-column">
                  <label className="inline-check">
                    <input type="checkbox" checked={personalizationNeed} onChange={(e) => setPersonalizationNeed(e.target.checked)} />
                    Necessidade real de personalização validada
                  </label>
                  <label>
                    Disponibilidade regional
                    <select value={regionalAvailability} onChange={(e) => setRegionalAvailability(e.target.value as typeof regionalAvailability)}>
                      <option value="available">Disponível</option>
                      <option value="unavailable">Indisponível</option>
                      <option value="unknown">Desconhecida</option>
                    </select>
                  </label>
                  <label>
                    Adequação do produto
                    <select value={productSuitability} onChange={(e) => setProductSuitability(e.target.value as typeof productSuitability)}>
                      <option value="suitable">Adequado</option>
                      <option value="conditional">Condicional</option>
                      <option value="unsuitable">Inadequado</option>
                      <option value="unknown">Desconhecido</option>
                    </select>
                  </label>
                </div>
                <div className="button-row">
                  <button className="button button-primary" disabled={!canOperate || status === 'saving'}>Avaliar prontidão Custom</button>
                  <button type="button" className="button button-subtle" onClick={() => void loadReadinessHistory()} disabled={status === 'loading'}>Histórico de prontidão</button>
                </div>
                {readinessResult && (
                  <div className="state state-pending">
                    <strong>Status:</strong> {readinessResult.status}
                    {readinessResult.blockers.length > 0 && ` · Bloqueios: ${readinessResult.blockers.join(', ')}`}
                    {readinessResult.alternatives.length > 0 && ` · Alternativas: ${readinessResult.alternatives.join(', ')}`}
                  </div>
                )}
                {readinessHistory.length > 0 && (
                  <p className="muted">Registros no histórico de prontidão: {readinessHistory.length}</p>
                )}
              </form>

              <form className="panel form-grid" onSubmit={(e) => void createProposal(e)}>
                <h3>2. Construtor visual &amp; Prévia do comprador Amazon Custom (US-17-04)</h3>
                <div className="two-column">
                  <div className="stack">
                    <label>Texto do comprador (preview)<input value={previewText} maxLength={24} onChange={(e) => setPreviewText(e.target.value)} /></label>
                    <label>Cor da gravação<select value={previewColor} onChange={(e) => setPreviewColor(e.target.value)}><option value="#10243a">Azul Marinho (#10243a)</option><option value="#b45309">Dourado (#b45309)</option><option value="#111827">Preto Fosco (#111827)</option></select></label>
                    <label>Tipografia<select value={previewFont} onChange={(e) => setPreviewFont(e.target.value)}><option value="sans-serif">Moderna Sans</option><option value="serif">Clássica Serif</option><option value="monospace">Monoespaçada</option></select></label>
                    <label>Posição no item<select value={previewPlacement} onChange={(e) => setPreviewPlacement(e.target.value)}><option value="Centro frontal">Centro frontal</option><option value="Base inferior">Base inferior</option><option value="Lateral direita">Lateral direita</option></select></label>
                    <label>Acréscimo no preço ({active?.currency ?? 'USD'})<input value={previewPriceDelta} onChange={(e) => setPreviewPriceDelta(e.target.value)} /></label>
                  </div>
                  <div className="custom-preview-stage" aria-label="Prévia visual do comprador">
                    <strong>Pré-visualização do comprador</strong>
                    <svg viewBox="0 0 320 170" role="img" aria-label="Simulação visual do produto personalizado">
                      <rect x="20" y="16" width="280" height="138" rx="14" fill="#eef3f8" stroke="#b7c8d8" />
                      <text x="160" y="42" textAnchor="middle" fontSize="11" fill="#526a82">{previewPlacement}</text>
                      <text x="160" y="96" textAnchor="middle" fontSize="20" fontWeight="700" fontFamily={previewFont} fill={previewColor}>
                        {previewText || 'Seu texto'}
                      </text>
                      <text x="160" y="138" textAnchor="middle" fontSize="11" fill="#526a82">+ {previewPriceDelta} {active?.currency ?? 'USD'}</text>
                    </svg>
                    <small className="muted">Reflete as opções enviadas no payload captured/production para a fila Custom.</small>
                  </div>
                </div>
                <div className="two-column" style={{ marginTop: 12 }}>
                  <label>ID da proposta Custom<input value={proposalId} onChange={(e) => setProposalId(e.target.value)} required /></label>
                  <label>Versão do modelo econômico<input value={modelVersion} onChange={(e) => setModelVersion(e.target.value)} required /></label>
                  <label>Versão da regra<input value={ruleVersion} onChange={(e) => setRuleVersion(e.target.value)} /></label>
                  <label>Handoff para produção<input value={productionHandoff} onChange={(e) => setProductionHandoff(e.target.value)} required /></label>
                  <label>Evidências de custo (opcional, vírgula)<input value={costRefs} onChange={(e) => setCostRefs(e.target.value)} /></label>
                  <label>Evidências logísticas (opcional, vírgula)<input value={logisticsRefs} onChange={(e) => setLogisticsRefs(e.target.value)} /></label>
                  <label className="inline-check"><input type="checkbox" checked={costsValidated} onChange={(e) => setCostsValidated(e.target.checked)} /> Custos validados</label>
                  <label className="inline-check"><input type="checkbox" checked={logisticsValidated} onChange={(e) => setLogisticsValidated(e.target.checked)} /> Logística validada</label>
                </div>
                <button className="button button-primary" disabled={!canOperate || status === 'saving'}>Preparar proposta Custom</button>
              </form>

              {currentProposal && (
                <div className="panel stack">
                  <div className="panel-heading">
                    <strong>Proposta {currentProposal.proposalId} · rev {currentProposal.revision}</strong>
                    <span className="status-chip status-pending">{currentProposal.status}</span>
                  </div>
                  <div className="two-column">
                    <label>Referência de autorização<input value={authRef} onChange={(e) => setAuthRef(e.target.value)} /></label>
                    <label>Correlation ID (ativação)<input value={correlationId} onChange={(e) => setCorrelationId(e.target.value)} /></label>
                  </div>
                  <div className="button-row">
                    <button type="button" className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void reviseProposal()}>Revisar proposta</button>
                    <button type="button" className="button button-primary" disabled={!canApprove || status === 'saving'} onClick={() => void approveProposal()}>Aprovar Custom</button>
                    <button type="button" className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void checkActivation()}>Checar gate de ativação</button>
                  </div>
                  {proposalHistory.length > 0 && <pre className="dossier-json">{JSON.stringify(proposalHistory, null, 2)}</pre>}
                </div>
              )}
            </>
          )}
          {message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}
        </div>
      )}
    </section>
  );
}
