import { useEffect, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { contextNoticeLive, contextNoticeRole } from '../../ui/context';

const MAX_REPORT_BYTES = 5 * 1024 * 1024;

export function ReportImportPanel({ active, api, connected, onReload }: { active: OperationContext | null; api: ApiClient; connected: boolean; onReload: () => void }) {
  const [csvText, setCsvText] = useState('');
  const [name, setName] = useState('relatorio.csv');
  const [busy, setBusy] = useState<'idle' | 'preview' | 'import'>('idle');
  const [message, setMessage] = useState('');
  const [messageKind, setMessageKind] = useState<'status' | 'error'>('status');
  const [preview, setPreview] = useState<Awaited<ReturnType<ApiClient['previewReport']>> | null>(null);
  const [previewText, setPreviewText] = useState<string | null>(null);
  const [result, setResult] = useState<Awaited<ReturnType<ApiClient['importReport']>> | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const previewRef = useRef<HTMLElement | null>(null);
  const requestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : '';

  function showFailure(failure: unknown, fallback: string) { setMessageKind('error'); setMessage(failure instanceof ApiError ? `${failure.message}${failure.errorLine ? ` Linha ${failure.errorLine}.` : ''}${failure.code ? ` Código: ${failure.code}.` : ''}` : fallback); }
  function setContent(next: string) { requestRef.current += 1; if (new Blob([next]).size > MAX_REPORT_BYTES) { setMessageKind('error'); setMessage('O conteúdo excede o limite de 5 MB.'); return; } setCsvText(next); setPreview(null); setPreviewText(null); setResult(null); setMessageKind('status'); setMessage(''); }

  function chooseFile(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    const requestId = ++requestRef.current;
    if (!file) return;
    if (file.size > MAX_REPORT_BYTES) { setMessageKind('error'); setMessage('O arquivo excede o limite de 5 MB.'); return; }
    setName(file.name);
    const reader = new FileReader();
    reader.onload = () => { if (requestId !== requestRef.current) return; setContent(typeof reader.result === 'string' ? reader.result : ''); setMessageKind('status'); setMessage('Arquivo carregado para validação; ainda não foi enviado.'); };
    reader.onerror = () => { if (requestId !== requestRef.current) return; setMessageKind('error'); setMessage('Não foi possível ler o arquivo.'); };
    reader.readAsText(file, 'UTF-8');
  }

  async function validate() {
    if (!active || !connected || !csvText.trim()) return;
    const requestId = ++requestRef.current;
    setBusy('preview'); setMessageKind('status'); setMessage('Validando formato e preparando prévia…'); setResult(null);
    try { const next = await api.previewReport(active, csvText, name); if (requestId !== requestRef.current) return; setPreview(next); setPreviewText(csvText); setMessage(next.duplicate ? 'Prévia válida, mas este conteúdo já foi importado neste contexto.' : 'Prévia válida; revise as linhas antes de importar.'); }
    catch (failure) { if (requestId !== requestRef.current) return; setPreview(null); setPreviewText(null); showFailure(failure, 'Não foi possível validar o relatório.'); }
    finally { if (requestId === requestRef.current) setBusy('idle'); }
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !connected || !preview || previewText !== csvText || !preview.checksum) return;
    const requestId = ++requestRef.current;
    setBusy('import'); setMessageKind('status'); setMessage('Importando o conteúdo validado…'); setResult(null);
    try {
      const imported = await api.importReport(active, csvText, name, preview.checksum);
      if (requestId !== requestRef.current) return;
      setResult(imported);
      if (imported.status === 'imported') { setMessageKind('status'); setMessage(`${imported.acceptedCount} linha(s) nova(s) importada(s); a origem foi registrada.`); onReload(); }
      else if (imported.status === 'duplicate' || imported.duplicate) { setMessageKind('status'); setMessage('Este conteúdo já estava importado; nenhuma linha nova foi registrada.'); }
      else { setMessageKind('error'); setMessage('O relatório não foi importado. Revise o resultado.'); }
    } catch (failure) { if (requestId !== requestRef.current) return; showFailure(failure, 'Não foi possível importar o relatório.'); }
    finally { if (requestId === requestRef.current) setBusy('idle'); }
  }

  const previewCurrent = Boolean(preview && previewText === csvText && preview.checksum);
  useEffect(() => { requestRef.current += 1; setCsvText(''); setName('relatorio.csv'); setBusy('idle'); setMessageKind('status'); setMessage(''); setPreview(null); setPreviewText(null); setResult(null); }, [scopeKey, connected]);
  useEffect(() => { if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [connected]);
  useEffect(() => { if (previewCurrent) previewRef.current?.focus(); else if (message) messageRef.current?.focus(); }, [previewCurrent, message]);
  return <section className="panel" aria-busy={busy !== 'idle'}>
    <div className="panel-heading"><div><h2>Importar relatório</h2><p className="muted">Use o formato normalizado para trazer sessões, visualizações e pedidos. Arquivos brutos exportados da Amazon precisam ser convertidos antes.</p></div></div>
    {!connected && <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para importar.</StateView></div>}
    <details><summary>Ver formato esperado</summary><p className="muted">Colunas obrigatórias: <code>sku,date,sessions,page_views,orders</code>. Opcionais: <code>units_ordered,revenue,currency</code>.</p><pre className="csv-template">{'sku,date,sessions,page_views,orders,units_ordered,revenue,currency\n<SKU>,<YYYY-MM-DD>,<SESSIONS>,<PAGE_VIEWS>,<ORDERS>,<UNITS_ORDERED>,<REVENUE>,<CURRENCY>'}</pre></details>
    <form className="form-grid" onSubmit={(event) => void submit(event)}>
      <label>Nome do arquivo<input value={name} onChange={(event) => setName(event.target.value)} disabled={!connected || busy !== 'idle'} /></label>
      <label>Arquivo UTF-8 (máx. 5 MB)<input type="file" accept=".csv,text/csv" onChange={chooseFile} disabled={!connected || busy !== 'idle'} /></label>
      <label>Conteúdo CSV<textarea value={csvText} onChange={(event) => setContent(event.target.value)} rows={8} disabled={!connected || busy !== 'idle'} placeholder="Cole aqui o conteúdo normalizado" /></label>
      <div className="button-row"><button type="button" className="button button-subtle" onClick={() => void validate()} disabled={!connected || !csvText.trim() || busy !== 'idle'}>{busy === 'preview' ? 'Validando…' : 'Validar prévia'}</button><button className="button button-primary" disabled={!connected || !previewCurrent || busy !== 'idle'}>{busy === 'import' ? 'Importando…' : preview?.duplicate ? 'Importar novamente' : 'Importar relatório'}</button></div>
    </form>
    {message && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role={contextNoticeRole(messageKind)} aria-live={contextNoticeLive(messageKind)}>{message}</p></div>}
    {preview && previewCurrent && <section ref={previewRef} tabIndex={-1} className="report-preview" aria-label="Prévia do relatório" aria-live="polite"><div className="panel-heading"><h3>Prévia validada</h3><span className={`status-chip ${preview.duplicate ? 'status-stale' : 'status-ready'}`}>{preview.duplicate ? 'Duplicata' : 'Válida'}</span></div><p className="muted">{preview.rowsCount} linha(s) · {preview.period ?? 'período não informado'} · checksum {preview.checksum}</p>{preview.warnings.length > 0 && <StateView state="stale">Avisos: {preview.warnings.join(' · ')}</StateView>}<div className="table-scroll"><table><caption className="sr-only">Primeiras linhas do relatório</caption><thead><tr>{Object.keys(preview.previewRows[0] ?? {}).map((key) => <th key={key}>{key}</th>)}</tr></thead><tbody>{preview.previewRows.map((row, index) => <tr key={index}>{Object.keys(preview.previewRows[0] ?? {}).map((key) => <td key={key}>{typeof row[key] === 'object' ? JSON.stringify(row[key]) : String(row[key] ?? '')}</td>)}</tr>)}</tbody></table></div></section>}
    {result && <div className={`state ${result.duplicate ? 'state-stale' : 'state-pending'}`} role="status">{result.evidenceId && <>Origem registrada: {result.evidenceId}. </>}{result.duplicate ? <>Duplicata: 0 linha(s) nova(s).</> : <>Linhas aceitas: {result.acceptedCount}. </>}{result.period && <>Período: {result.period}. </>}{result.warnings.length > 0 && <>Avisos: {result.warnings.join(' · ')}. </>}</div>}
  </section>;
}
