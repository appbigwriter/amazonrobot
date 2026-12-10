import { useEffect, useRef, useState } from 'react';
import type { ApiClient, ListingDraft, ProductRequirements } from '../../ui/api';
import type { OperationContext, ProductRow } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import { ApiError } from '../../ui/api';
import { StateView } from '../../ui/components';

export function DynamicListingForm({ active, products, api, connected }: { active: OperationContext | null; products: ProductRow[]; api: ApiClient; connected: boolean }) {
  const [productId, setProductId] = useState('');
  const [requirements, setRequirements] = useState<ProductRequirements | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [draft, setDraft] = useState<ListingDraft | null>(null);
  const [status, setStatus] = useState<'idle' | 'loading' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const requestRef = useRef(0);
  const scopeKey = active ? contextKey(active) : '';
  useEffect(() => { requestRef.current += 1; setProductId(''); setRequirements(null); setValues({}); setDraft(null); setStatus('idle'); setMessage(''); }, [scopeKey, connected]);
  async function loadRequirements(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !connected || !productId) return;
    const requestId = ++requestRef.current; setStatus('loading'); setDraft(null); setMessage('Consultando campos aplicáveis…');
    try { const result = await api.productRequirements(active, productId); if (requestId !== requestRef.current) return; setRequirements(result); setValues(Object.fromEntries(result.requiredFields.map((field) => [field, '']))); setStatus('idle'); setMessage(result.status === 'requirements_available' ? 'Campos carregados; preencha somente o que conseguir comprovar.' : 'A fonte não forneceu um schema utilizável.'); }
    catch (error) { if (requestId !== requestRef.current) return; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar os campos.'); }
  }
  async function prepareDraft(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !connected || !productId || !requirements || requirements.status !== 'requirements_available') return;
    const missing = requirements.requiredFields.filter((field) => !values[field]?.trim());
    if (missing.length) { setStatus('error'); setMessage(`Campos obrigatórios pendentes: ${missing.join(' · ')}`); return; }
    const requestId = ++requestRef.current; setStatus('saving'); setMessage('Preparando rascunho para revisão…');
    try { const result = await api.listingDraft(active, productId, values); if (requestId !== requestRef.current) return; setDraft(result); setStatus('idle'); setMessage('Rascunho gerado; nada foi publicado.'); }
    catch (error) { if (requestId !== requestRef.current) return; setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar o rascunho.'); }
  }
  const unavailable = requirements && requirements.status !== 'requirements_available';
  return <section className="panel" aria-busy={status === 'loading' || status === 'saving'}><div className="panel-heading"><div><h2>Formulário dinâmico do listing</h2><p className="muted">Campos derivados do schema retornado pela Amazon; o preenchimento prepara um rascunho revisável e não publica.</p></div></div>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar o schema.</StateView> : <form className="form-grid" onSubmit={(event) => void loadRequirements(event)}><label>Produto<select value={productId} onChange={(event) => { setProductId(event.target.value); setRequirements(null); setDraft(null); }} disabled={status === 'loading' || status === 'saving'} required><option value="">Selecione um produto</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name} · {product.sku}</option>)}</select></label><button className="button button-primary" disabled={!productId || status === 'loading' || status === 'saving'}>Carregar campos</button></form>}{message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}{requirements && !unavailable && <form className="stack" onSubmit={(event) => void prepareDraft(event)} style={{ marginTop: 16 }}><p className="muted">Tipo: {requirements.productType ?? 'não informado'} · schema: {requirements.schemaVersion ?? 'não informado'}</p>{requirements.requiredFields.map((field) => <label key={field}>{field}<input value={values[field] ?? ''} onChange={(event) => setValues((current) => ({ ...current, [field]: event.target.value }))} aria-label={`Atributo ${field}`} required /></label>)}<button className="button button-primary" disabled={status === 'saving' || !requirements.requiredFields.length}>{status === 'saving' ? 'Preparando…' : 'Preparar rascunho revisável'}</button></form>}{requirements && unavailable && <StateView state="empty">O schema não está disponível; nenhum atributo foi inventado.</StateView>}{draft && <div className="stack" style={{ marginTop: 16 }}><h3>Rascunho preparado</h3><label>Título<input readOnly value={draft.title} /></label><label>Descrição<textarea readOnly rows={6} value={draft.description} /></label>{draft.missingData.length > 0 && <StateView state="stale">Dados faltantes: {draft.missingData.join(' · ')}</StateView>}{draft.reviewWarnings.length > 0 && <StateView state="stale">Avisos: {draft.reviewWarnings.join(' · ')}</StateView>}</div>}</section>;
}
