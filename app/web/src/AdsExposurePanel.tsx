import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { AdsExposurePreviewResult } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { exposureStatusClass, exposureStatusLabel } from '../../ui/exposure';

type FormState = { from: string; to: string; limit: string; observedSpend: string; observedStatus: string; pending: string; reservations: string; safetyMargin: string; calculatedAt: string; policyRevision: string; currentPolicyRevision: string; spendAge: string; tolerance: string; nativeLimitVerified: boolean };
const initialForm: FormState = { from: '', to: '', limit: '', observedSpend: '', observedStatus: '', pending: '', reservations: '', safetyMargin: '', calculatedAt: '', policyRevision: '', currentPolicyRevision: '', spendAge: '', tolerance: '', nativeLimitVerified: false };

export function AdsExposurePanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [form, setForm] = useState<FormState>(initialForm);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error' | 'forbidden'>('idle');
  const [message, setMessage] = useState('');
  const [result, setResult] = useState<AdsExposurePreviewResult | null>(null);
  const resultRef = useRef<HTMLElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const requestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : '';
  const update = (key: keyof FormState, value: string | boolean) => setForm((current) => ({ ...current, [key]: value }));
  useEffect(() => { if (result) resultRef.current?.focus(); }, [result]);
  useEffect(() => { if (status === 'error' || status === 'forbidden') messageRef.current?.focus(); }, [status]);
  useEffect(() => { requestRef.current += 1; setForm(initialForm); setResult(null); setStatus('idle'); setMessage(''); if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [scopeKey, connected]);

  async function preview(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !connected) return;
    const requestId = ++requestRef.current;
    setStatus('loading'); setMessage(''); setResult(null);
    try {
      const parseList = (value: string, label: string): Array<Record<string, unknown>> => { if (!value.trim()) return []; const parsed = JSON.parse(value) as unknown; if (!Array.isArray(parsed) || parsed.some((item) => !item || typeof item !== 'object' || Array.isArray(item))) throw new Error(`${label} precisa ser uma lista JSON de objetos.`); return parsed as Array<Record<string, unknown>>; };
      const spendAge = form.spendAge.trim() ? Number(form.spendAge) : null;
      if (spendAge !== null && (!Number.isInteger(spendAge) || spendAge < 0)) throw new Error('Idade do gasto precisa ser um número inteiro não negativo.');
      if (!form.observedStatus) throw new Error('Informe se o gasto observado é conhecido, estimado ou desconhecido.');
      const value = await api.adsExposurePreview(active, { period: { from: form.from, to: form.to }, limit: form.limit, observedSpend: form.observedSpend.trim() || null, pendingEstimates: parseList(form.pending, 'Estimativas pendentes'), reservations: parseList(form.reservations, 'Reservas'), safetyMargin: form.safetyMargin, calculatedAt: form.calculatedAt, policyRevision: form.policyRevision, observedSpendStatus: form.observedStatus, nativeLimitVerified: form.nativeLimitVerified, currentPolicyRevision: form.currentPolicyRevision, spendAgeSeconds: spendAge, toleranceSeconds: Number(form.tolerance) });
      if (requestId !== requestRef.current) return;
      setResult(value); setStatus('idle'); setMessage('Prévia calculada pelo servidor; nenhuma campanha ou orçamento foi alterado.');
    } catch (error) { if (requestId !== requestRef.current) return; setStatus(error instanceof ApiError && error.status === 403 ? 'forbidden' : 'error'); setMessage(error instanceof ApiError ? error.message : error instanceof Error ? error.message : 'Não foi possível calcular a prévia de exposição.'); }
  }

  const freshnessStatus = String(result?.freshness.status ?? 'unknown');
  const snapshotStatus = String(result?.snapshot.status ?? 'unknown');
  return <section className="panel" aria-busy={status === 'loading'}><div className="panel-heading"><div><h2>Exposição Ads</h2><p className="muted">Prévia somente leitura de limite, gasto observado, reservas e estimativas. Não autoriza investimento nem pausa campanhas.</p></div><span className={`status-chip ${status === 'forbidden' ? 'status-empty' : connected && result ? exposureStatusClass(snapshotStatus, freshnessStatus) : 'status-empty'}`}>{connected && result ? exposureStatusLabel(snapshotStatus, freshnessStatus) : 'Não consultada'}</span></div>{!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar exposição.</StateView></div> : status === 'forbidden' ? <div ref={messageRef} tabIndex={-1}><StateView state="forbidden">O servidor não autorizou consultar a exposição neste contexto.</StateView></div> : <><form className="form-grid" onSubmit={(event) => void preview(event)}><div className="two-column"><label>Período inicial<input type="date" value={form.from} onChange={(event) => update('from', event.target.value)} required /></label><label>Período final<input type="date" value={form.to} onChange={(event) => update('to', event.target.value)} required /></label></div><div className="two-column"><label>Limite declarado<input inputMode="decimal" value={form.limit} onChange={(event) => update('limit', event.target.value)} placeholder="Use ponto decimal" required /></label><label>Gasto observado (opcional)<input inputMode="decimal" value={form.observedSpend} onChange={(event) => update('observedSpend', event.target.value)} placeholder="Use ponto decimal" /></label></div><label>Status do gasto<select value={form.observedStatus} onChange={(event) => update('observedStatus', event.target.value)} required><option value="">Selecione</option><option value="known">Conhecido</option><option value="estimated">Estimado</option><option value="unknown">Desconhecido</option></select></label><div className="two-column"><label>Margem de segurança<input inputMode="decimal" value={form.safetyMargin} onChange={(event) => update('safetyMargin', event.target.value)} placeholder="Use ponto decimal" required /></label><label>Tolerância (segundos)<input inputMode="numeric" value={form.tolerance} onChange={(event) => update('tolerance', event.target.value)} required /></label></div><div className="two-column"><label>Política observada<input value={form.policyRevision} onChange={(event) => update('policyRevision', event.target.value)} required /></label><label>Política atual<input value={form.currentPolicyRevision} onChange={(event) => update('currentPolicyRevision', event.target.value)} required /></label></div><div className="two-column"><label>Calculado em<input type="datetime-local" value={form.calculatedAt} onChange={(event) => update('calculatedAt', event.target.value)} required /></label><label>Idade do gasto (segundos)<input inputMode="numeric" value={form.spendAge} onChange={(event) => update('spendAge', event.target.value)} placeholder="Vazio se desconhecida" /></label></div><label className="inline-check"><input type="checkbox" checked={form.nativeLimitVerified} onChange={(event) => update('nativeLimitVerified', event.target.checked)} /> Limite nativo confirmado pela fonte</label><label>Estimativas pendentes (JSON, opcional)<textarea rows={3} value={form.pending} onChange={(event) => update('pending', event.target.value)} placeholder="[] ou lista persistida de objetos" /></label><label>Reservas (JSON, opcional)<textarea rows={3} value={form.reservations} onChange={(event) => update('reservations', event.target.value)} placeholder="[] ou lista persistida de objetos" /></label><button className="button button-primary" disabled={status === 'loading'}>{status === 'loading' ? 'Calculando…' : 'Calcular prévia'}</button></form>{status === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error">{message}</StateView></div>}{message && status === 'idle' && <p className="connection-notice" role="status">{message}</p>}{result && <article ref={resultRef} tabIndex={-1} className="report-comparison" aria-live="polite" aria-labelledby="ads-exposure-result"><div className="panel-heading"><h3 id="ads-exposure-result">Resultado server-authoritative</h3><span className={`status-chip ${exposureStatusClass(snapshotStatus, freshnessStatus)}`}>{exposureStatusLabel(snapshotStatus, freshnessStatus)}</span></div><p className="muted">Fonte: {result.source} · fórmula: {result.formula}</p>{freshnessStatus !== 'current' && <StateView state="stale">A disponibilidade calculada está bloqueada até atualizar política/gasto. {JSON.stringify(result.freshness)}</StateView>}<pre className="dossier-json">{JSON.stringify(result.snapshot, null, 2)}</pre><p className="muted">Mutação externa: {result.externalMutation ? 'reportada pelo servidor' : 'não executada'}</p></article>}</>}</section>;
}
