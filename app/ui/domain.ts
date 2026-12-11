export type ContextKey = `${string}:${string}`;
export type DataState = 'loading' | 'ready' | 'empty' | 'error' | 'stale' | 'forbidden' | 'partial';

import type { ReactNode } from 'react';

export interface OperationContext {
  id: string;
  accountId: string;
  accountName: string;
  marketplaceId: string;
  marketplaceName: string;
  currency: string;
  timezone: string;
  permission: 'read' | 'operate' | 'approve' | 'admin';
}

export interface MetricValue {
  id: string;
  label: string;
  value: number | null;
  formattedValue?: string;
  unit: string;
  state: DataState;
  period: string;
  updatedAt: string | null;
  source: string | null;
  definition: string;
  definitionRevision?: string;
  coverage?: string;
  note?: string;
  quality?: 'available' | 'partial' | 'estimated' | 'not_calculable' | 'missing';
  missingInputs?: string[];
  comparison?: {
    value: string | number;
    unit?: string;
    period: string;
    definition: string;
    source: string | null;
    reason?: string;
  };
}

export interface ProductRow {
  id: string;
  name: string;
  asin: string;
  sku: string;
  state: 'observed' | 'proposed' | 'unknown';
  lastObserved: string | null;
  marketplaceId: string;
  version?: number;
}

export interface EvidenceRef {
  id: string;
  title: string;
  revision: string;
  source: string;
  access: 'available' | 'forbidden' | 'unavailable' | 'quarantined';
  observedAt: string | null;
  excerpt?: string;
  excerptHighlight?: string;
  locator?: { page?: number; line?: number; label?: string; section?: string; offset?: number; anchor?: string };
  caseId?: string;
  verificationResult?: string;
  action?: ReactNode;
}

export interface ProposalRevision {
  proposalId: string;
  revision: number;
  payloadHash: string;
  status: 'draft' | 'pending' | 'approved' | 'rejected' | 'changes_requested' | 'expired' | 'superseded';
  before: Record<string, string>;
  after: Record<string, string>;
  evidence: EvidenceRef[];
  canDecide: boolean;
  baseVersion?: string;
  costStatus?: 'known' | 'estimated' | 'unknown';
  policyBlockedReason?: string;
}

export interface TableQuery {
  search: string;
  sortBy: string;
  direction: 'asc' | 'desc';
  page: number;
  pageSize: number;
  selectedIds: string[];
  queryVersion: number;
}

export interface ContextSwitchState {
  active: OperationContext | null;
  requested: OperationContext | null;
  requestId: number;
  status: 'idle' | 'pending' | 'error' | 'revoked';
}

export function acceptContextResponse(state: ContextSwitchState, requestId: number, next: OperationContext | null): ContextSwitchState {
  if (requestId !== state.requestId || !next || (state.requested && contextKey(next) !== contextKey(state.requested))) return state;
  return { active: next, requested: null, requestId, status: 'idle' };
}

export function uniqueRowIds<T extends { id: string }>(rows: T[]): { valid: true } | { valid: false; duplicateId: string } {
  const seen = new Set<string>();
  for (const row of rows) {
    if (seen.has(row.id)) return { valid: false, duplicateId: row.id };
    seen.add(row.id);
  }
  return { valid: true };
}

export function comparisonAllowed(left: { period: string; definition: string; source: string | null }, right: { period: string; definition: string; source: string | null }): { allowed: boolean; reason?: string } {
  if (left.period !== right.period) return { allowed: false, reason: 'Períodos incompatíveis.' };
  if (left.definition !== right.definition) return { allowed: false, reason: 'Definições incompatíveis.' };
  if (left.source !== right.source) return { allowed: false, reason: 'Fontes ou cobertura incompatíveis.' };
  return { allowed: true };
}

export const contextKey = (context: OperationContext): ContextKey =>
  `${context.accountId}:${context.marketplaceId}`;

export function metricDisplay(metric: MetricValue): string {
  if (metric.state === 'forbidden') return 'Sem permissão';
  if (metric.state === 'error') return 'Falha ao consultar';
  if (metric.state === 'loading') return 'Carregando…';
  if (metric.value === null || metric.state === 'empty') return 'Indisponível';
  return metric.formattedValue ?? String(metric.value);
}

export function sortRows<T extends Record<string, unknown>>(rows: T[], key: string, direction: 'asc' | 'desc'): T[] {
  return [...rows].sort((a, b) => {
    const left = String(a[key] ?? '');
    const right = String(b[key] ?? '');
    const result = left.localeCompare(right, 'pt-BR', { numeric: true, sensitivity: 'base' });
    return direction === 'asc' ? result : -result;
  });
}

export function nextTableQuery(query: TableQuery, patch: Partial<TableQuery>): TableQuery {
  const changesQuery = ['search', 'sortBy', 'direction'].some((key) => key in patch);
  return {
    ...query,
    ...patch,
    page: changesQuery ? 1 : patch.page ?? query.page,
    selectedIds: changesQuery ? [] : patch.selectedIds ?? query.selectedIds,
    queryVersion: changesQuery ? query.queryVersion + 1 : query.queryVersion,
  };
}

export function validateTableFilter(field: string, operator: string, value: string): { valid: true } | { valid: false; message: string } {
  const numericOps = new Set(['gt', 'lt']);
  if (numericOps.has(operator) && ['name', 'asin', 'sku', 'state'].includes(field)) {
    return { valid: false, message: `Operador "${operator}" é incompatível com campo textual "${field}".` };
  }
  if (operator === 'equals' && value.trim().length === 0 && field === 'asin') {
    return { valid: false, message: 'Informe um valor para igualdade exata em ASIN.' };
  }
  return { valid: true };
}

export function actionAvailability(context: OperationContext, required: OperationContext['permission']): { allowed: boolean; reason?: string } {
  const levels = { read: 0, operate: 1, approve: 2, admin: 3 };
  if (levels[context.permission] < levels[required]) return { allowed: false, reason: `Requer competência ${required}; servidor deve revalidar.` };
  return { allowed: true };
}

export function idempotencyKey(scope: ContextKey, intent: string, revision: number): string {
  return `${scope}:${intent}:${revision}`;
}

export function shouldCreateIntent(existingKeys: Set<string>, key: string): boolean {
  if (existingKeys.has(key)) return false;
  existingKeys.add(key);
  return true;
}

export function focusLoopIndex(count: number, current: number, forward: boolean): number {
  if (count <= 0) return -1;
  const next = current + (forward ? 1 : -1);
  return (next + count) % count;
}

export type DecisionApprovalState = 'idle' | 'loading' | 'approved' | 'error' | 'unknown';

export function decisionCanSubmit(canApprove: boolean, revisionStatus: string, state: DecisionApprovalState): boolean {
  return canApprove && revisionStatus === 'draft' && state !== 'loading' && state !== 'approved' && state !== 'unknown';
}

export function decisionFailureState(retryable: boolean): Extract<DecisionApprovalState, 'error' | 'unknown'> {
  return retryable ? 'unknown' : 'error';
}

export type WorkflowStatus = 'detected' | 'investigating' | 'prepared' | 'awaiting_approval' | 'executing' | 'verifying' | 'completed' | 'blocked';

export function canAdvanceWorkflow(from: WorkflowStatus, to: WorkflowStatus, hasEvidence: boolean): { allowed: boolean; reason?: string } {
  if (to === 'completed' && !hasEvidence) return { allowed: false, reason: 'Critério de resolução exige evidência.' };
  const order: WorkflowStatus[] = ['detected', 'investigating', 'prepared', 'awaiting_approval', 'executing', 'verifying', 'completed'];
  if (from === 'blocked' || to === 'blocked') return { allowed: true };
  if (order.indexOf(to) !== order.indexOf(from) + 1) return { allowed: false, reason: 'Transição fora do workflow.' };
  return { allowed: true };
}
