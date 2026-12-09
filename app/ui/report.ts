import type { ReportComparisonResult, ReportHistoryItem } from './api';
import type { OperationContext } from './domain';

function csvCell(value: string | number | null): string {
  const text = value == null ? '' : String(value);
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

/** Exporta somente metadados persistidos já autorizados pelo endpoint de histórico. */
export function reportHistoryCsv(items: ReportHistoryItem[]): string {
  const rows = items.map((item) => [item.evidenceId, item.name, item.checksum, item.period, item.rowsCount, item.coverage, item.warnings.join(' | '), item.collectedAt]);
  return [['evidence_id', 'name', 'checksum', 'period', 'rows_count', 'coverage', 'warnings', 'collected_at'], ...rows].map((row) => row.map((value) => csvCell(value as string | number | null)).join(',')).join('\n');
}

export function reportHistoryFilename(context: OperationContext): string {
  const safe = (value: string) => value.replace(/[^a-zA-Z0-9._-]+/g, '_');
  return `historico-relatorios-${safe(context.accountId)}-${safe(context.marketplaceId)}.csv`;
}

export function comparisonReportJson(result: ReportComparisonResult): string {
  return JSON.stringify({ scope: result.context, period: result.period, report_id: result.reportId, metric_ref: result.metricRef, quality: result.quality, comparison: result.comparison, coverage: result.coverage, limitations: result.limitations, evidence_refs: result.evidenceRefs, causal_claim: result.causalClaim, external_mutation: result.externalMutation }, null, 2);
}

export function comparisonReportFilename(context: OperationContext, reportId: string): string {
  const safe = (value: string) => value.replace(/[^a-zA-Z0-9._-]+/g, '_');
  return `comparacao-relatorio-${safe(context.accountId)}-${safe(context.marketplaceId)}-${safe(reportId)}.json`;
}

export interface ReportComparison { rowDelta: number; coverageChanged: boolean; periodChanged: boolean; checksumChanged: boolean; warningsAdded: string[]; }

export type ReportHistoryCoverageFilter = 'all' | 'complete' | 'partial' | 'unknown';

export interface ReportHistoryFilters {
  coverage?: ReportHistoryCoverageFilter;
  query?: string;
}

/** Filtra apenas os metadados já retornados pelo histórico autorizado. */
export function filterReportHistory(items: ReportHistoryItem[], filters: ReportHistoryFilters = {}): ReportHistoryItem[] {
  const coverage = filters.coverage ?? 'all';
  const query = (filters.query ?? '').trim().toLocaleLowerCase();
  return items.filter((item) => {
    const normalizedCoverage = item.coverage === 'complete' || item.coverage === 'partial' ? item.coverage : 'unknown';
    if (coverage !== 'all' && normalizedCoverage !== coverage) return false;
    if (!query) return true;
    const haystack = [item.name, item.evidenceId, item.checksum ?? '', item.period ?? '', ...item.warnings].join(' ').toLocaleLowerCase();
    return haystack.includes(query);
  });
}

export function compareReports(left: ReportHistoryItem, right: ReportHistoryItem): ReportComparison {
  const beforeWarnings = new Set(left.warnings);
  return { rowDelta: right.rowsCount - left.rowsCount, coverageChanged: left.coverage !== right.coverage, periodChanged: left.period !== right.period, checksumChanged: left.checksum !== right.checksum, warningsAdded: right.warnings.filter((warning) => !beforeWarnings.has(warning)) };
}

export function reportComparisonStatusLabel(status: string): string {
  if (status === 'ready') return 'Resultado suportado';
  if (status === 'inconclusive') return 'Inconclusivo';
  return 'Resultado desconhecido';
}

export function reportComparisonStatusClass(status: string): 'status-pending' | 'status-stale' | 'status-empty' {
  if (status === 'ready') return 'status-pending';
  if (status === 'inconclusive') return 'status-stale';
  return 'status-empty';
}
