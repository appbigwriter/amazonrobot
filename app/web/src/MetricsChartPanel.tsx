import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function MetricsChartPanel({
  active,
  api,
  connected,
  periodDays,
}: {
  active: OperationContext | null;
  api: ApiClient;
  connected: boolean;
  periodDays: number | 'all';
}) {
  const [series, setSeries] = useState<Array<Record<string, unknown>>>([]);
  const [metricFilter, setMetricFilter] = useState('sessions');
  const [status, setStatus] = useState<'idle' | 'loading' | 'error'>('idle');
  const [message, setMessage] = useState('');

  useEffect(() => {
    if (!active || !connected) {
      setSeries([]);
      return;
    }
    let cancelled = false;
    setStatus('loading');
    setMessage('');
    const end = new Date();
    const startDate =
      periodDays === 'all'
        ? undefined
        : new Date(end.getTime() - periodDays * 86_400_000).toISOString().slice(0, 10);
    void api
      .metricSeries(active, { metricName: metricFilter, startDate, endDate: end.toISOString().slice(0, 10) })
      .then((items) => {
        if (!cancelled) {
          setSeries(items);
          setStatus('idle');
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setStatus('error');
          setMessage(error instanceof ApiError ? error.message : 'Não foi possível consultar série temporal.');
        }
      });
    return () => {
      cancelled = true;
    };
  }, [active, connected, metricFilter, periodDays, api]);

  const points = series.map((item) => ({
    label: `${String(item.period_start ?? '')}..${String(item.period_end ?? '')}`,
    value: Number(item.value ?? 0),
    coverage: String(item.coverage ?? 'observed'),
  }));
  const maxVal = Math.max(1, ...points.map((p) => p.value));

  return (
    <section className="panel" aria-busy={status === 'loading'}>
      <div className="panel-heading">
        <div>
          <h2>Evolução temporal de métricas ({periodDays === 'all' ? 'Todo período' : `${periodDays}d`})</h2>
          <p className="muted">Série temporal persistida em PostgreSQL (`metric_series`); valores nunca são interpolados.</p>
        </div>
        <label className="period-control">
          Métrica
          <select value={metricFilter} onChange={(e) => setMetricFilter(e.target.value)} disabled={!connected}>
            <option value="sessions">Sessões</option>
            <option value="page_views">Visualizações</option>
            <option value="orders">Pedidos</option>
            <option value="revenue">Receita</option>
            <option value="conversion_rate">Conversão</option>
            <option value="margin">Margem</option>
            <option value="acos">ACoS</option>
            <option value="roas">ROAS</option>
          </select>
        </label>
      </div>
      {!connected ? (
        <StateView state="empty">Conecte uma chave de acesso para visualizar gráficos observados.</StateView>
      ) : status === 'error' ? (
        <StateView state="error">{message}</StateView>
      ) : points.length === 0 ? (
        <StateView state="empty">Nenhum ponto observado nesta métrica e janela temporal. Importe um Business Report para gerar série.</StateView>
      ) : (
        <div className="stack">
          <svg className="chart-svg" viewBox="0 0 600 180" role="img" aria-label={`Gráfico de ${metricFilter}`}>
            {points.map((pt, idx) => {
              const slotW = Math.max(24, Math.floor(540 / Math.max(1, points.length)));
              const barW = Math.min(48, Math.max(12, slotW - 10));
              const x = 30 + idx * slotW;
              const h = Math.max(4, Math.round((pt.value / maxVal) * 120));
              const y = 145 - h;
              return (
                <g key={`${pt.label}-${idx}`}>
                  <rect x={x} y={y} width={barW} height={h} rx={4} fill="#0f62fe" />
                  <text x={x + barW / 2} y={Math.max(14, y - 5)} textAnchor="middle" fontSize="11" fill="#10243a">
                    {pt.value}
                  </text>
                  <text x={x + barW / 2} y={168} textAnchor="middle" fontSize="9" fill="#526a82">
                    {pt.label.slice(-5)}
                  </text>
                </g>
              );
            })}
          </svg>
          <div className="table-scroll">
            <table>
              <caption className="sr-only">Pontos observados da série temporal</caption>
              <thead><tr><th>Período</th><th>Métrica</th><th>Valor</th><th>Cobertura</th></tr></thead>
              <tbody>
                {points.map((pt, i) => (
                  <tr key={`${pt.label}-${i}`}><td>{pt.label}</td><td>{metricFilter}</td><td>{pt.value}</td><td>{pt.coverage}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
