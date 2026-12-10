import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { OnboardingPayload } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import { StateView } from '../../ui/components';

const statusLabels: Record<string, string> = {
  draft: 'Rascunho',
  waiting_data: 'Aguardando dados',
  ready_to_start: 'Pronto para iniciar',
};

const moduleSourceModes = [
  { value: 'observed', label: 'Leitura autorizada (observed)' },
  { value: 'imported', label: 'Importação de relatório (imported)' },
  { value: 'assisted', label: 'Etapa assistida (assisted)' },
  { value: 'provided', label: 'Declarado pela equipe (provided)' },
] as const;

export function OnboardingPanel({
  active,
  api,
  connected,
  onNavigate,
}: {
  active: OperationContext | null;
  api: ApiClient;
  connected: boolean;
  onNavigate: (path: string) => void;
}) {
  const [payload, setPayload] = useState<OnboardingPayload | null>(null);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [objective, setObjective] = useState('');
  const [brand, setBrand] = useState('');
  const [selectedProductId, setSelectedProductId] = useState('');
  const [sourceRef, setSourceRef] = useState('amazon:listings-items');
  const [sourceMode, setSourceMode] = useState<'provided' | 'observed' | 'imported' | 'assisted'>('observed');
  const [sourceLabel, setSourceLabel] = useState('Catálogo Amazon (leitura)');
  const [sourceStatus, setSourceStatus] = useState<'available' | 'unavailable'>('available');
  const messageRef = useRef<HTMLParagraphElement | null>(null);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const requestRef = useRef(0);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : '';
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));

  async function load() {
    if (!active || !connected) return;
    const requestId = ++requestRef.current;
    setStatus('loading');
    setMessage('');
    try {
      const next = await api.onboarding(active);
      if (requestId !== requestRef.current) return;
      setPayload(next);
      const savedObj = next.session.answers.objective;
      if (savedObj?.known && typeof savedObj.value === 'string') setObjective(savedObj.value);
      const savedBrand = next.session.answers.brand;
      if (savedBrand?.known && typeof savedBrand.value === 'string') setBrand(savedBrand.value);
      setSelectedProductId((current) => current || next.availableProducts[0]?.id || '');
      setStatus('idle');
    } catch (error) {
      if (requestId !== requestRef.current) return;
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o onboarding.');
    }
  }

  useEffect(() => {
    requestRef.current += 1;
    setPayload(null);
    setMessage('');
    setStatus('idle');
    if (!connected && wasConnectedRef.current) offlineRef.current?.focus();
    wasConnectedRef.current = connected;
    void load();
  }, [scopeKey, connected, api]);

  useEffect(() => {
    if (status === 'error' || message) messageRef.current?.focus();
  }, [status, message]);

  async function saveAnswer(field: string, value: unknown, sourceType = 'provided', refName = 'onboarding_form') {
    if (!active || !payload || !canOperate) return;
    setStatus('saving');
    setMessage('Salvando progresso no servidor…');
    try {
      const next = await api.saveOnboardingAnswer(active, {
        field,
        value,
        sourceType,
        sourceRef: refName,
        expectedRevision: payload.session.revision,
      });
      setPayload(next);
      setStatus('idle');
      setMessage(value === null ? `Campo "${field}" registrado como desconhecido (ainda não sei).` : `Resposta de "${field}" salva na revisão ${next.session.revision}.`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError && error.status === 409
        ? 'A sessão mudou no servidor; atualize antes de continuar.'
        : error instanceof ApiError ? error.message : 'Não foi possível salvar a resposta.');
    }
  }

  async function mapProduct(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !payload || !canOperate || !selectedProductId) return;
    setStatus('saving');
    setMessage('Vinculando produto prioritário…');
    try {
      const next = await api.addOnboardingProduct(active, {
        productId: selectedProductId,
        sourceRef: 'catalog:selected',
        expectedRevision: payload.session.revision,
      });
      setPayload(next);
      setStatus('idle');
      setMessage('Produto vinculado ao escopo de onboarding.');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível vincular o produto.');
    }
  }

  async function mapSource(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !payload || !canOperate || !sourceRef.trim()) return;
    setStatus('saving');
    setMessage('Registrando fonte autorizada…');
    try {
      const next = await api.addOnboardingSource(active, {
        sourceRef: sourceRef.trim(),
        mode: sourceMode,
        label: sourceLabel.trim() || undefined,
        status: sourceStatus,
        expectedRevision: payload.session.revision,
      });
      setPayload(next);
      setStatus('idle');
      setMessage('Fonte mapeada na sessão de onboarding.');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível mapear a fonte.');
    }
  }

  async function resolveConflict(field: string, value: unknown, sourceType: string, refName: string) {
    if (!active || !payload || !canOperate) return;
    setStatus('saving');
    setMessage('Registrando resolução com fonte citada…');
    try {
      const next = await api.resolveOnboardingContradiction(active, {
        field,
        value,
        sourceType,
        sourceRef: refName,
        expectedRevision: payload.session.revision,
      });
      setPayload(next);
      setStatus('idle');
      setMessage(`Contradição de "${field}" resolvida mantendo a fonte "${refName}".`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível resolver a contradição.');
    }
  }

  async function prepareDiagnostic() {
    if (!active || !payload || !canOperate) return;
    setStatus('saving');
    setMessage('Verificando pré-requisitos para iniciar diagnóstico…');
    try {
      const next = await api.prepareOnboardingDiagnostic(active, {
        commandId: `onb:${active.id}:${payload.session.revision}`,
        expectedRevision: payload.session.revision,
      });
      setPayload(next);
      setStatus('idle');
      const prep = next.preparedDiagnostic;
      setMessage(
        prep?.status === 'ready_to_start'
          ? 'Diagnóstico pronto para iniciar; nenhuma execução externa foi disparada.'
          : `Diagnóstico aguardando dados (${(prep?.blockingReasons ?? []).join(', ')})${prep?.alternative ? ` · alternativa: ${prep.alternative}` : ''}.`,
      );
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar o diagnóstico.');
    }
  }

  if (!connected) {
    return (
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Onboarding e entrevista</h2>
            <p className="muted">Lacunas permanecem explícitas; concluir não confirma saúde.</p>
          </div>
        </div>
        <div ref={offlineRef} tabIndex={-1}>
          <StateView state="empty">Conecte uma chave de acesso para carregar e salvar o progresso da operação.</StateView>
        </div>
      </section>
    );
  }

  return (
    <div className="stack" aria-busy={status === 'loading' || status === 'saving'}>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Sessão de onboarding</h2>
            <p className="muted">Progresso persistido por operação, conta e marketplace. Campos desconhecidos nunca viram zero.</p>
          </div>
          <div className="button-row">
            {payload && (
              <span className={`status-chip ${payload.session.status === 'ready_to_start' ? 'status-ready' : 'status-pending'}`}>
                {statusLabels[payload.session.status] ?? payload.session.status} · rev {payload.session.revision}
              </span>
            )}
            <button className="button button-subtle" onClick={() => void load()} disabled={status === 'loading' || status === 'saving'}>
              Atualizar
            </button>
          </div>
        </div>

        {status === 'loading' && <StateView state="loading">Consultando sessão persistida…</StateView>}
        {message && (
          <p ref={messageRef} tabIndex={-1} className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>
            {message}
          </p>
        )}

        {payload && (
          <div className="stack">
            <div>
              <h3>Entrevista adaptativa ({payload.questions.questions.length} pendência(s))</h3>
              {payload.questions.questions.length === 0 ? (
                <p className="connection-notice" role="status">Todas as perguntas obrigatórias iniciais foram respondidas.</p>
              ) : (
                <ul className="queue-list">
                  {payload.questions.questions.map((q) => (
                    <li key={q.questionId}>
                      <span>
                        <strong>{q.question}</strong>
                        <br />
                        <span className="muted">{q.purpose === 'resolve_contradiction' ? 'Resolver contradição' : 'Preencher lacuna'} · campo {q.field}</span>
                      </span>
                      <span className="status-chip status-pending">{q.field}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {payload.session.contradictions.length > 0 && (
              <div className="panel" role="region" aria-label="Contradições pendentes">
                <h3>Contradições para resolver</h3>
                {payload.session.contradictions.map((conflict) => {
                  const prevSource = String(conflict.previous.source_ref ?? 'anterior');
                  const currSource = String(conflict.current.source_ref ?? 'atual');
                  const prevType = String(conflict.previous.source_type ?? 'provided');
                  const currType = String(conflict.current.source_type ?? 'observed');
                  return (
                    <div key={conflict.field} className="stack">
                      <p>
                        Campo <strong>{conflict.field}</strong>: "{String(conflict.previous.value ?? '—')}" ({prevSource}) vs "{String(conflict.current.value ?? '—')}" ({currSource})
                      </p>
                      <div className="button-row">
                        <button className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void resolveConflict(conflict.field, conflict.previous.value, prevType, prevSource)}>
                          Manter "{String(conflict.previous.value ?? '')}" ({prevSource})
                        </button>
                        <button className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void resolveConflict(conflict.field, conflict.current.value, currType, currSource)}>
                          Manter "{String(conflict.current.value ?? '')}" ({currSource})
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            <div className="form-grid">
              <label>
                Objetivo principal da operação
                <input value={objective} onChange={(e) => setObjective(e.target.value)} disabled={!canOperate || status === 'saving'} placeholder="Ex.: Explicar baixa visibilidade dos SKUs piloto" />
              </label>
              <div className="button-row">
                <button className="button button-primary" disabled={!canOperate || status === 'saving' || !objective.trim()} onClick={() => void saveAnswer('objective', objective.trim())}>
                  Salvar objetivo
                </button>
                <button className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void saveAnswer('objective', null, 'assisted')}>
                  Ainda não sei (objetivo)
                </button>
              </div>

              <label>
                Marca / linha comercial (opcional)
                <input value={brand} onChange={(e) => setBrand(e.target.value)} disabled={!canOperate || status === 'saving'} placeholder="Ex.: Marca própria ou desconhecida" />
              </label>
              <div className="button-row">
                <button className="button button-subtle" disabled={!canOperate || status === 'saving' || !brand.trim()} onClick={() => void saveAnswer('brand', brand.trim())}>
                  Salvar marca
                </button>
                <button className="button button-subtle" disabled={!canOperate || status === 'saving'} onClick={() => void saveAnswer('brand', null, 'assisted')}>
                  Ainda não sei (marca)
                </button>
              </div>
            </div>

            <form className="form-grid" onSubmit={(e) => void mapProduct(e)}>
              <h3>Produtos iniciais no escopo ({payload.session.products.length})</h3>
              <label>
                Produto já cadastrado/importado
                <select value={selectedProductId} onChange={(e) => setSelectedProductId(e.target.value)} disabled={!canOperate || status === 'saving'}>
                  <option value="">Selecione um produto</option>
                  {payload.availableProducts.map((p) => (
                    <option key={p.id} value={p.id}>{p.name} · SKU {p.sku} · ASIN {p.asin}</option>
                  ))}
                </select>
              </label>
              <div className="button-row">
                <button className="button button-subtle" disabled={!canOperate || status === 'saving' || !selectedProductId}>
                  Vincular produto ao onboarding
                </button>
                <button type="button" className="button button-subtle" onClick={() => onNavigate('/produtos')}>
                  Ir para Produtos
                </button>
              </div>
              {payload.session.products.length > 0 && (
                <ul>
                  {payload.session.products.map((p) => (
                    <li key={p.productId}>SKU {p.sku ?? '—'} · ASIN {p.asin ?? '—'} · fonte {p.sourceRef}</li>
                  ))}
                </ul>
              )}
            </form>

            <form className="form-grid" onSubmit={(e) => void mapSource(e)}>
              <h3>Fontes autorizadas iniciais ({payload.session.sources.length})</h3>
              <label>
                Referência da fonte
                <input value={sourceRef} onChange={(e) => setSourceRef(e.target.value)} disabled={!canOperate || status === 'saving'} />
              </label>
              <label>
                Modo operacional
                <select value={sourceMode} onChange={(e) => setSourceMode(e.target.value as typeof sourceMode)} disabled={!canOperate || status === 'saving'}>
                  {moduleSourceModes.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
                </select>
              </label>
              <label>
                Descrição
                <input value={sourceLabel} onChange={(e) => setSourceLabel(e.target.value)} disabled={!canOperate || status === 'saving'} />
              </label>
              <label>
                Disponibilidade
                <select value={sourceStatus} onChange={(e) => setSourceStatus(e.target.value as 'available' | 'unavailable')} disabled={!canOperate || status === 'saving'}>
                  <option value="available">Disponível</option>
                  <option value="unavailable">Indisponível (usar modo assistido)</option>
                </select>
              </label>
              <button className="button button-subtle" disabled={!canOperate || status === 'saving' || !sourceRef.trim()}>
                Mapear fonte
              </button>
              {payload.session.sources.length > 0 && (
                <ul>
                  {payload.session.sources.map((s) => (
                    <li key={s.sourceRef}>{s.sourceRef} · modo {s.mode} · estado {s.status}</li>
                  ))}
                </ul>
              )}
            </form>

            <div className="panel-heading">
              <div>
                <h3>Preparar início do diagnóstico</h3>
                <p className="muted">Verifica lacunas e fontes antes de encaminhar para a Central de Diagnóstico.</p>
              </div>
              <div className="button-row">
                <button className="button button-primary" disabled={!canOperate || status === 'saving'} onClick={() => void prepareDiagnostic()}>
                  Revisar e preparar diagnóstico
                </button>
                {payload.session.status === 'ready_to_start' && (
                  <button className="button button-subtle" onClick={() => onNavigate('/diagnosticos')}>
                    Abrir Diagnósticos
                  </button>
                )}
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
