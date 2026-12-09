import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ProductRecommendation } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext, ProductRow } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { readinessStatusClass, readinessStatusLabel } from '../../ui/readiness';

export function ReadinessPanel({ title, area, active, products, api, connected }: { title: string; area: 'ads' | 'custom'; active: OperationContext | null; products: ProductRow[]; api: ApiClient; connected: boolean }) {
  const [productId, setProductId] = useState('');
  const [items, setItems] = useState<ProductRecommendation[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [hasQueried, setHasQueried] = useState(false);
  const resultRef = useRef<HTMLDivElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const requestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : '';
  useEffect(() => { requestRef.current += 1; setProductId(''); setItems([]); setMessage(''); setStatus('idle'); setHasQueried(false); if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [scopeKey, area, connected]);
  useEffect(() => { if (items.length > 0) resultRef.current?.focus(); }, [items]);
  useEffect(() => { if (status === 'error' || (status === 'idle' && hasQueried && productId && items.length === 0)) messageRef.current?.focus(); }, [status, hasQueried, productId, items.length]);
  async function fetchReadiness() {
    if (!active || !connected || !productId) return;
    const requestId = ++requestRef.current;
    setStatus('loading'); setHasQueried(true); setItems([]); setMessage('Consultando fatos e pendências…');
    try {
      const result = await api.recommendations(active, productId);
      if (requestId !== requestRef.current) return;
      setItems(result.filter((item) => item.area === area));
      setStatus('idle');
      setMessage('Readiness calculado somente com evidências retornadas; nenhuma campanha/programa foi alterado.');
    } catch (error) {
      if (requestId !== requestRef.current) return;
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar readiness.');
    }
  }
  async function load(event: React.FormEvent) { event.preventDefault(); await fetchReadiness(); }
  return <section className="panel" aria-busy={status === 'loading'}><div className="panel-heading"><div><h2>{title}</h2><p className="muted">Leitura de prontidão contextual: bloqueios e evidências necessárias, sem afirmar elegibilidade ausente.</p></div><span className="status-chip status-empty">Somente leitura</span></div>{!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar readiness.</StateView></div> : <form className="form-grid" onSubmit={(event) => void load(event)}><label>Produto<select value={productId} onChange={(event) => { setProductId(event.target.value); setItems([]); setMessage(''); setHasQueried(false); setStatus('idle'); }} disabled={status === 'loading'} required><option value="">Selecione um produto</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name} · {product.sku}</option>)}</select></label><button className="button button-primary" disabled={!productId || status === 'loading'}>{status === 'loading' ? 'Consultando…' : 'Consultar readiness'}</button></form>}{connected && status === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error" onRetry={() => void fetchReadiness()}>{message}</StateView></div>}{connected && status !== 'error' && message && <p className="connection-notice" role="status">{message}</p>}{connected && items.length > 0 && <div ref={resultRef} tabIndex={-1} className="stack" style={{ marginTop: 16 }} aria-live="polite" aria-label="Resultado de prontidão">{items.map((item, index) => <article className="recommendation-card" key={`${item.area}-${index}`}><div className="panel-heading"><h3>{area === 'ads' ? 'Aquisição' : 'Personalização'}</h3><span className={`status-chip ${readinessStatusClass(item.status)}`}>{readinessStatusLabel(item.status)}</span></div>{item.rationale.length > 0 && <><strong>Fundamentos</strong><ul>{item.rationale.map((value) => <li key={value}>{value}</li>)}</ul></>}{item.blockers.length > 0 && <StateView state="stale">Bloqueios: {item.blockers.join(' · ')}</StateView>}{item.requiredEvidence.length > 0 && <p className="muted"><strong>Evidências necessárias:</strong> {item.requiredEvidence.join(' · ')}</p>}{item.evidenceRefs.length > 0 && <p className="muted"><strong>Fontes relacionadas:</strong> {item.evidenceRefs.join(' · ')}</p>}<p><strong>Próximo passo:</strong> {item.nextStep}</p>{item.sideEffects.length > 0 && <p className="muted"><strong>Efeitos externos declarados:</strong> {item.sideEffects.join(' · ')}</p>}</article>)}</div>}{connected && status === 'idle' && hasQueried && productId && items.length === 0 && <div ref={messageRef} tabIndex={-1}><StateView state="empty">Nenhuma recomendação retornada para este produto e área.</StateView></div>}</section>;
}
