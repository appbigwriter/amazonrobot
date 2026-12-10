import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ReportComparisonResult, ReportHistoryItem } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { contextKey } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { compareReports, filterReportHistory, reportComparisonStatusClass, reportComparisonStatusLabel, reportHistoryCsv, reportHistoryFilename, type ReportHistoryCoverageFilter } from '../../ui/report';
import { auditCoverageClass, auditCoverageLabel } from '../../ui/audit';

type ComparisonStatus = 'idle' | 'loading' | 'error' | 'ready';

export function ReportHistoryPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [items, setItems] = useState<ReportHistoryItem[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error' | 'stale'>('idle');
  const [message, setMessage] = useState('');
  const [compareIds, setCompareIds] = useState<[string, string] | null>(null);
  const [downloadStatus, setDownloadStatus] = useState<'idle' | 'saving' | 'success' | 'error'>('idle');
  const [comparisonStatus, setComparisonStatus] = useState<ComparisonStatus>('idle');
  const [comparisonMessage, setComparisonMessage] = useState('');
  const [comparison, setComparison] = useState<ReportComparisonResult | null>(null);
  const [comparisonDownloadStatus, setComparisonDownloadStatus] = useState<'idle' | 'saving' | 'success' | 'error'>('idle');
  const [lastExportId, setLastExportId] = useState<string | null>(null);
  const comparisonExportKeyRef = useRef<string | undefined>(undefined);
  const loadRequestRef = useRef(0);
  const comparisonRequestRef = useRef(0);
  const comparisonExportRequestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const focusTargetRef = useRef<'message' | 'result' | null>(null);
  const [form, setForm] = useState({ reportId: '', from: '', to: '', metricRef: '', baseline: '', current: '', evidenceRefs: '' });
  const [filters, setFilters] = useState<{ coverage: ReportHistoryCoverageFilter; query: string }>({ coverage: 'all', query: '' });
  const scopeKey = active ? contextKey(active) : '';

  async function load(focus = false) {
    const requestId = ++loadRequestRef.current;
    if (!active || !connected) return;
    if (focus) focusTargetRef.current = 'result';
    setStatus('loading'); setMessage('');
    try { const next = await api.reportHistory(active); if (requestId !== loadRequestRef.current) return; setItems(next); setStatus('idle'); }
    catch (error) { if (requestId !== loadRequestRef.current) return; focusTargetRef.current = 'message'; setStatus(items.length ? 'stale' : 'error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o histórico de relatórios.'); }
  }
  useEffect(() => { comparisonRequestRef.current += 1; comparisonExportRequestRef.current += 1; comparisonExportKeyRef.current = undefined; setCompareIds(null); setDownloadStatus('idle'); setComparison(null); setComparisonStatus('idle'); setComparisonDownloadStatus('idle'); setComparisonMessage(''); setFilters({ coverage: 'all', query: '' }); setForm({ reportId: '', from: '', to: '', metricRef: '', baseline: '', current: '', evidenceRefs: '' }); void load(); }, [scopeKey, connected]);
  useEffect(() => { if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [connected]);

  const visibleItems = filterReportHistory(items, filters);

  function exportHistory() {
    if (!visibleItems.length || !active) return;
    setDownloadStatus('saving');
    try { const blob = new Blob([reportHistoryCsv(visibleItems)], { type: 'text/csv;charset=utf-8' }); if (typeof URL.createObjectURL !== 'function') throw new Error('download_unavailable'); const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = reportHistoryFilename(active); anchor.rel = 'noopener'; anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 0); setDownloadStatus('success'); }
    catch { focusTargetRef.current = 'message'; setDownloadStatus('error'); }
  }

  async function runComparison(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !connected) return;
    const requestId = ++comparisonRequestRef.current;
    comparisonExportRequestRef.current += 1;
    comparisonExportKeyRef.current = undefined;
    setComparisonStatus('loading'); setComparisonMessage(''); setComparison(null);
    try {
      const baseline = JSON.parse(form.baseline) as Record<string, unknown>;
      const current = JSON.parse(form.current) as Record<string, unknown>;
      if (!baseline || Array.isArray(baseline) || typeof baseline !== 'object' || !current || Array.isArray(current) || typeof current !== 'object') throw new Error('As observações precisam ser objetos JSON.');
      const evidenceRefs = form.evidenceRefs.split(',').map((value) => value.trim()).filter(Boolean);
      if (!form.reportId.trim() || !form.from || !form.to || !form.metricRef.trim()) throw new Error('Informe relatório, período e métrica antes de comparar.');
      const result = await api.compareReports(active, { reportId: form.reportId.trim(), period: { from: form.from, to: form.to }, baseline, current, metricRef: form.metricRef.trim(), evidenceRefs });
      if (requestId !== comparisonRequestRef.current) return;
      setComparison(result); focusTargetRef.current = 'result'; setComparisonStatus('ready');
    } catch (error) { if (requestId !== comparisonRequestRef.current) return; focusTargetRef.current = 'message'; setComparisonStatus('error'); setComparisonMessage(error instanceof ApiError ? error.message : error instanceof SyntaxError ? 'Observações inválidas: use JSON válido.' : error instanceof Error ? error.message : 'Não foi possível comparar os períodos.'); }
  }

  async function exportComparison() {
    if (!active || !comparison) return;
    const requestId = ++comparisonExportRequestRef.current;
    setComparisonDownloadStatus('saving');
    if (!comparisonExportKeyRef.current) comparisonExportKeyRef.current = crypto.randomUUID();
    try {
      const created = await api.createReportExport(active, { report_id: comparison.reportId, context: comparison.context, period: comparison.period, metric_ref: comparison.metricRef, quality: comparison.quality, comparison: comparison.comparison, coverage: comparison.coverage, limitations: comparison.limitations, evidence_refs: comparison.evidenceRefs, causal_claim: comparison.causalClaim, external_mutation: comparison.externalMutation }, 900, comparisonExportKeyRef.current);
      const metadata = await api.getExecutionExportMetadata(active, created.id); const expiresAt = metadata.expiresAt ? Date.parse(metadata.expiresAt) : NaN;
      if (metadata.id !== created.id || metadata.checksum !== created.checksum) throw new ApiError('Os metadados da exportação não conferem; nada foi baixado.', 409, 'export_checksum_mismatch');
      if (metadata.expiresAt && (!Number.isFinite(expiresAt) || expiresAt <= Date.now())) throw new ApiError('A exportação autorizada expirou antes do download.', 410, 'export_expired');
      const exported = await api.getExecutionExport(active, created.id); if (requestId !== comparisonExportRequestRef.current) return; setLastExportId(created.id); const blob = new Blob([JSON.stringify(exported.payload, null, 2)], { type: 'application/json;charset=utf-8' }); if (typeof URL.createObjectURL !== 'function') throw new Error('download_unavailable'); const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = `team-amazon-reports-${created.id}.json`; anchor.rel = 'noopener'; anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 0); setComparisonDownloadStatus('success');
    } catch (error) { if (requestId !== comparisonExportRequestRef.current) return; focusTargetRef.current = 'message'; setComparisonDownloadStatus('error'); setComparisonMessage(error instanceof ApiError ? error.message : 'Não foi possível preparar a exportação autorizada.'); }
  }

  async function downloadFormat(format: 'csv' | 'xlsx' | 'html' | 'pdf') {
    if (!active || !lastExportId) return;
    try {
      const file = await api.downloadExportRendered(active, lastExportId, format);
      if (typeof URL.createObjectURL !== 'function') return;
      const url = URL.createObjectURL(file.blob);
      const anchor = document.createElement('a');
      anchor.href = url; anchor.download = file.filename; anchor.click();
      setTimeout(() => URL.revokeObjectURL(url), 0);
    } catch (error) {
      setComparisonDownloadStatus('error');
      setComparisonMessage(error instanceof ApiError ? error.message : `Não foi possível exportar (${format}).`);
    }
  }

  useEffect(() => { if (focusTargetRef.current === 'message') { focusTargetRef.current = null; messageRef.current?.focus(); } else if (focusTargetRef.current === 'result') { focusTargetRef.current = null; const result = document.querySelector<HTMLElement>('.report-operational-comparison .report-comparison'); if (result) { result.tabIndex = -1; result.focus(); } } }, [status, downloadStatus, comparisonStatus, comparisonDownloadStatus, comparison, items, comparisonMessage, message]);

  const metadataComparison = compareIds ? (() => { const left = visibleItems.find((item) => item.evidenceId === compareIds[0]); const right = visibleItems.find((item) => item.evidenceId === compareIds[1]); return left && right ? { left, right, summary: compareReports(left, right) } : null; })() : null;
  const comparisonClass = comparison ? reportComparisonStatusClass(comparison.status) : 'status-empty';

  return <section className="panel" aria-busy={status === 'loading' || downloadStatus === 'saving' || comparisonStatus === 'loading'}>
    <div className="panel-heading"><div><h2>Histórico de relatórios</h2><p className="muted">Arquivos importados neste contexto, com cobertura e avisos retornados pelo servidor.</p></div><div className="button-row"><button className="button button-subtle" onClick={exportHistory} disabled={!visibleItems.length || downloadStatus === 'saving'}>{downloadStatus === 'saving' ? 'Preparando…' : 'Exportar exibidos'}</button><button className="button button-subtle" onClick={() => void load(true)} disabled={!connected || status === 'loading'}>Atualizar</button></div></div>
    {downloadStatus === 'success' && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role="status">Download preparado: confirme no navegador onde o arquivo foi salvo.</p></div>}{downloadStatus === 'error' && <div ref={messageRef} tabIndex={-1} className="state state-error" role="alert">O navegador não permitiu preparar o download. Tente novamente ou copie os dados por uma ferramenta autorizada.</div>}
    {!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar históricos.</StateView></div> : status === 'loading' ? <StateView state="loading">Consultando relatórios persistidos…</StateView> : status === 'error' ? <StateView state="error" onRetry={() => void load()}>{message}</StateView> : <>
      {status === 'stale' && <div ref={messageRef} tabIndex={-1}><StateView state="stale"><span>{message || 'O histórico exibido pode estar desatualizado.'}</span><button className="button button-subtle" onClick={() => void load(true)}>Atualizar histórico</button></StateView></div>}
      {items.length === 0 ? <StateView state="empty">Nenhum relatório persistido neste contexto.</StateView> : <><form className="two-column report-history-filters" onSubmit={(event) => event.preventDefault()}><label>Buscar relatório, evidência ou checksum<input value={filters.query} onChange={(event) => { setFilters((current) => ({ ...current, query: event.target.value })); setCompareIds(null); }} /></label><label>Cobertura<select value={filters.coverage} onChange={(event) => { setFilters((current) => ({ ...current, coverage: event.target.value as ReportHistoryCoverageFilter })); setCompareIds(null); }}><option value="all">Todas</option><option value="complete">Completa</option><option value="partial">Parcial</option><option value="unknown">Desconhecida</option></select></label></form><p className="muted" role="status">Exibindo {visibleItems.length} de {items.length} relatório(s). Selecione dois arquivos para comparar metadados; o conteúdo bruto não é recriado nem exportado.</p><ol className="report-history">{visibleItems.map((item) => <li key={item.evidenceId}><div className="panel-heading"><strong>{item.name}</strong><span className={`status-chip ${item.coverage === 'partial' ? 'status-stale' : item.coverage === 'complete' ? 'status-pending' : 'status-empty'}`}>{item.coverage === 'partial' ? 'Cobertura parcial' : item.coverage === 'complete' ? 'Cobertura completa' : 'Cobertura desconhecida'}</span></div><p className="muted">{item.rowsCount} linha(s) · {item.period ?? 'período não informado'} · coletado em {item.collectedAt ?? 'data não informada'}</p><p className="muted">Checksum: {item.checksum ?? 'não informado'} · evidência {item.evidenceId}</p>{item.warnings.length > 0 && <p className="muted">Avisos: {item.warnings.join(' · ')}</p>}<label className="inline-check"><input type="checkbox" checked={compareIds?.includes(item.evidenceId) ?? false} onChange={() => setCompareIds((current) => { const id = item.evidenceId; if (current?.includes(id)) return null; if (!current) return [id, '']; if (current[1] === '') return [current[0], id]; return [id, '']; })} /> Marcar para comparação</label></li>)}</ol>{metadataComparison && <article className="report-comparison"><h3>Comparação de metadados</h3><p><strong>{metadataComparison.left.name}</strong> → <strong>{metadataComparison.right.name}</strong></p><ul><li>Linhas: {metadataComparison.left.rowsCount} → {metadataComparison.right.rowsCount} ({metadataComparison.summary.rowDelta >= 0 ? '+' : ''}{metadataComparison.summary.rowDelta})</li><li>Cobertura mudou: {metadataComparison.summary.coverageChanged ? 'sim' : 'não'}</li><li>Período mudou: {metadataComparison.summary.periodChanged ? 'sim' : 'não'}</li><li>Checksum mudou: {metadataComparison.summary.checksumChanged ? 'sim' : 'não'}</li></ul>{metadataComparison.summary.warningsAdded.length > 0 && <p className="muted">Avisos adicionados: {metadataComparison.summary.warningsAdded.join(' · ')}</p>}</article>}</>}
      <section className="panel report-operational-comparison"><div className="panel-heading"><div><h3>Comparação operacional</h3><p className="muted">O servidor valida compatibilidade, cobertura, referências e limitações. Nenhum total é inventado no navegador.</p></div><span className={`status-chip ${comparisonClass}`}>{comparison ? (comparison.status === 'ready' ? 'Resultado suportado' : 'Inconclusivo') : 'Não consultada'}</span></div><form className="form-grid" onSubmit={(event) => void runComparison(event)}><label>Identificador do relatório<input value={form.reportId} onChange={(event) => setForm((current) => ({ ...current, reportId: event.target.value }))} placeholder="ID persistido retornado pelo servidor" required /></label><div className="two-column"><label>Período inicial<input type="date" value={form.from} onChange={(event) => setForm((current) => ({ ...current, from: event.target.value }))} required /></label><label>Período final<input type="date" value={form.to} onChange={(event) => setForm((current) => ({ ...current, to: event.target.value }))} required /></label></div><label>Métrica ou referência<input value={form.metricRef} onChange={(event) => setForm((current) => ({ ...current, metricRef: event.target.value }))} placeholder="Nome da métrica observada" required /></label><label>Observação base (JSON)<textarea rows={4} value={form.baseline} onChange={(event) => setForm((current) => ({ ...current, baseline: event.target.value }))} placeholder="Cole a observação persistida do período base" required /></label><label>Observação atual (JSON)<textarea rows={4} value={form.current} onChange={(event) => setForm((current) => ({ ...current, current: event.target.value }))} placeholder="Cole a observação persistida do período atual" required /></label><label>Referências de evidência (opcional, separadas por vírgula)<input value={form.evidenceRefs} onChange={(event) => setForm((current) => ({ ...current, evidenceRefs: event.target.value }))} /></label><button className="button button-primary" disabled={comparisonStatus === 'loading'}>{comparisonStatus === 'loading' ? 'Comparando…' : 'Comparar no servidor'}</button></form>{comparisonStatus === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error">{comparisonMessage}</StateView></div>}{comparisonDownloadStatus === 'success' && <p className="connection-notice" role="status">Comparação exportada pelo servidor com escopo e limitações preservados.</p>}{comparisonDownloadStatus === 'error' && <div ref={messageRef} tabIndex={-1}><StateView state="error">{comparisonMessage || 'Não foi possível preparar a exportação autorizada.'}</StateView></div>}{comparison && <article className="report-comparison" aria-live="polite"><div className="panel-heading"><div><p><strong>{comparison.status === 'ready' ? 'Resultado suportado pela qualidade retornada.' : 'Resultado inconclusivo; não há afirmação causal.'}</strong></p><p>Cobertura: {comparison.coverage} · métrica: {comparison.metricRef || 'não informada'}</p></div><div className="button-row"><button className="button button-subtle" onClick={() => void exportComparison()} disabled={comparisonDownloadStatus === 'saving'}>{comparisonDownloadStatus === 'saving' ? 'Preparando…' : 'Exportar comparação autorizada'}</button>{lastExportId && <><button type="button" className="button button-subtle" onClick={() => void downloadFormat('csv')}>CSV</button><button type="button" className="button button-subtle" onClick={() => void downloadFormat('xlsx')}>XLSX</button><button type="button" className="button button-subtle" onClick={() => void downloadFormat('html')}>HTML / PDF</button></>}</div></div>{comparison.limitations.length > 0 && <StateView state="stale">Limitações: {comparison.limitations.join(' · ')}</StateView>}<pre className="dossier-json">{JSON.stringify(comparison.comparison, null, 2)}</pre>{comparison.evidenceRefs.length > 0 && <p className="muted">Evidências referenciadas: {comparison.evidenceRefs.join(' · ')}</p>}</article>}</section>
    </>}
    {lastExportId && <div className="button-row"><button type="button" className="button button-subtle" onClick={() => void downloadFormat('pdf')}>Baixar PDF autorizado</button></div>}
  </section>;
}
