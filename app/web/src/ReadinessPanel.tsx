import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ProductRecommendation } from '../../ui/api';
import type { OperationContext, ProductRow } from '../../ui/domain';
import { StateView } from '../../ui/components';

const statusMeta: Record<string, { label: string; className: string }> = { pending: { label: 'Pendências', className: 'status-stale' }, not_recommended: { label: 'Não recomendado', className: 'status-error' }, eligible_for_review: { label: 'Elegível para revisão', className: 'status-pending' } };

export function ReadinessPanel({ title, area, active, products, api, connected }: { title: string; area: 'ads' | 'custom'; active: OperationContext | null; products: ProductRow[]; api: ApiClient; connected: boolean }) {
  const [productId, setProductId] = useState('');
  const [items, setItems] = useState<ProductRecommendation[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [hasQueried, setHasQueried] = useState(false);
  useEffect(() => { setProductId(''); setItems([]); setMessage(''); setStatus('idle'); setHasQueried(false); }, [active?.id, area]);
  async function fetchReadiness() {
    if (!active || !connected || !productId) return;
    setStatus('loading'); setHasQueried(true); setMessage('Consultando fatos e pendências…');
    try {
      const result = await api.recommendations(active, productId);
      setItems(result.filter((item) => item.area === area));
      setStatus('idle');
      setMessage('Readiness calculado somente com evidências retornadas; nenhuma campanha/programa foi alterado.');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar readiness.');
    }
  }
  async function load(event: React.FormEvent) { event.preventDefault(); await fetchReadiness(); }
  return <section className="panel" aria-busy={status === 'loading'}><div className="panel-heading"><div><h2>{title}</h2><p className="muted">Leitura de prontidão contextual: bloqueios e evidências necessárias, sem afirmar elegibilidade ausente.</p></div><span className="status-chip status-empty">Somente leitura</span></div>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar readiness.</StateView> : <form className="form-grid" onSubmit={(event) => void load(event)}><label>Produto<select value={productId} onChange={(event) => { setProductId(event.target.value); setItems([]); setMessage(''); setHasQueried(false); setStatus('idle'); }} disabled={status === 'loading'} required><option value="">Selecione um produto</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name} · {product.sku}</option>)}</select></label><button className="button button-primary" disabled={!productId || status === 'loading'}>{status === 'loading' ? 'Consultando…' : 'Consultar readiness'}</button></form>}{status === 'error' && <StateView state="error" onRetry={() => void fetchReadiness()}>{message}</StateView>}{status !== 'error' && message && <p className="connection-notice" role="status">{message}</p>}{items.length > 0 && <div className="stack" style={{ marginTop: 16 }}>{items.map((item, index) => { const meta = statusMeta[item.status] ?? { label: item.status, className: 'status-empty' }; return <article className="recommendation-card" key={`${item.area}-${index}`}><div className="panel-heading"><h3>{area === 'ads' ? 'Aquisição' : 'Personalização'}</h3><span className={`status-chip ${meta.className}`}>{meta.label}</span></div>{item.rationale.length > 0 && <><strong>Fundamentos</strong><ul>{item.rationale.map((value) => <li key={value}>{value}</li>)}</ul></>}{item.blockers.length > 0 && <StateView state="stale">Bloqueios: {item.blockers.join(' · ')}</StateView>}{item.requiredEvidence.length > 0 && <p className="muted"><strong>Evidências necessárias:</strong> {item.requiredEvidence.join(' · ')}</p>}{item.evidenceRefs.length > 0 && <p className="muted"><strong>Fontes relacionadas:</strong> {item.evidenceRefs.join(' · ')}</p>}<p><strong>Próximo passo:</strong> {item.nextStep}</p>{item.sideEffects.length > 0 && <p className="muted"><strong>Efeitos externos declarados:</strong> {item.sideEffects.join(' · ')}</p>}</article>; })}</div>}{status === 'idle' && hasQueried && productId && items.length === 0 && <StateView state="empty">Nenhuma recomendação retornada para este produto e área.</StateView>}</section>;
}
