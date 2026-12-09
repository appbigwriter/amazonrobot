import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ReportHistoryItem } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function ReportHistoryPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [items, setItems] = useState<ReportHistoryItem[]>([]);
  const [status, setStatus] = useState<'idle' | 'loading' | 'error'>('idle');
  const [message, setMessage] = useState('');
  async function load() { if (!active || !connected) return; setStatus('loading'); setMessage(''); try { setItems(await api.reportHistory(active)); setStatus('idle'); } catch (error) { setStatus('error'); setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar o histórico de relatórios.'); } }
  useEffect(() => { void load(); }, [active?.id, connected]);
  return <section className="panel" aria-busy={status === 'loading'}><div className="panel-heading"><div><h2>Histórico de relatórios</h2><p className="muted">Arquivos importados neste contexto, com cobertura e avisos retornados pelo servidor.</p></div><button className="button button-subtle" onClick={() => void load()} disabled={!connected || status === 'loading'}>Atualizar</button></div>{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar históricos.</StateView> : status === 'loading' ? <StateView state="loading">Consultando relatórios persistidos…</StateView> : status === 'error' ? <StateView state="error" onRetry={() => void load()}>{message}</StateView> : items.length === 0 ? <StateView state="empty">Nenhum relatório persistido neste contexto.</StateView> : <ol className="report-history">{items.map((item) => <li key={item.evidenceId}><div className="panel-heading"><strong>{item.name}</strong><span className={`status-chip ${item.coverage === 'partial' ? 'status-stale' : 'status-ready'}`}>{item.coverage === 'partial' ? 'Cobertura parcial' : 'Cobertura completa'}</span></div><p className="muted">{item.rowsCount} linha(s) · {item.period ?? 'período não informado'} · coletado em {item.collectedAt ?? 'data não informada'}</p><p className="muted">Checksum: {item.checksum ?? 'não informado'} · evidência {item.evidenceId}</p>{item.warnings.length > 0 && <p className="muted">Avisos: {item.warnings.join(' · ')}</p>}</li>)}</ol>}</section>;
}
