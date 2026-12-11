import type { EvidenceRef, MetricValue, OperationContext, ProductRow, ProposalRevision } from './domain';

/**
 * Thin browser client for the server authority API. The UI never reads env vars
 * and never persists the authority token: it lives only in this instance.
 * Endpoint names are the internal Team Amazon contract, not Amazon endpoints.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly retryable: boolean;
  readonly errorLine?: number;
  readonly details?: Record<string, unknown>;

  constructor(message: string, status = 0, code = 'network_error', errorLine?: number, details?: Record<string, unknown>) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.retryable = status === 0 || status >= 500;
    this.errorLine = errorLine;
    this.details = details;
  }
}

export interface ApiSession {
  userId: string;
  displayName: string;
  token: string;
  contexts: OperationContext[];
}

export interface OperationalData {
  metrics: MetricValue[];
  products: ProductRow[];
  evidence: EvidenceRef[];
  cases: ApiCase[];
  tasks: ApiTask[];
  proposals: ProposalRevision[];
  generatedAt: string | null;
}

export interface ApiCase { id: string; title: string; status: string; hypothesis?: string; report?: string; nextAction?: string; scope?: Record<string, unknown>; evidenceRefs?: string[]; version: number; verified: boolean; }
export interface ApiTask { id: string; title: string; status: string; assignee?: string; criterion?: string; caseId?: string; priority: number; dependsOn: string[]; version: number; }
export interface VerificationResult { status: string; evidenceId: string | null; result: string; verificationKind: string; }
export interface DiagnosticResult { status: string; caseId?: string; facts: string[]; hypotheses: string[]; missingData: string[]; proposals: ProposalRevision[]; tasks: ApiTask[]; evidenceIds: string[]; message?: string; }
export interface ConversationAgentJob { id: string; taskId: string | null; specialty: string; status: string; version: number; }
export interface ConversationResult { status: string; message: string; caseId?: string; taskId?: string; proposalId?: string; references?: EvidenceRef[]; missingData?: string[]; agentJobs?: ConversationAgentJob[]; }
export interface AmazonImportResult { status: string; importedCount: number; hasMore: boolean; products: ProductRow[]; message?: string; }
export interface AmazonImportPreviewResult { status: string; itemsSeen: number; newCount: number; updateCount: number; conflictCount: number; conflicts: Array<{ sku: string; existingAsin: string; amazonAsin: string }>; hasMore: boolean; externalMutation: boolean; }
export interface ProductDossierModule { name: string; state: 'available' | 'enabled' | 'disabled' | 'waiting_data' | 'unavailable' | string; explanation: string | null; metrics: Record<string, unknown> | null; missingData: string[]; }
export interface ProductDossierPlan { state: string; owner: string | null; nextAction: string | null; status: string | null; missingData: string[]; }
export interface ProductDossierCase { caseId: string; status: string | null; owner: string | null; nextAction: string | null; evidenceRefs: string[]; }
export interface ProductDossierEvent { eventId: string; kind: string; occurredAt: string | null; actor: string | null; status: string | null; }
export interface ProductDossier { product: ProductRow; operationId: string | null; accountId: string | null; marketplaceId: string | null; currency: string | null; attributes: Record<string, unknown>; observed: Record<string, unknown>; archived: boolean; version: number; createdAt: string | null; updatedAt: string | null; plan?: ProductDossierPlan | null; cases?: ProductDossierCase[]; historyEvents?: ProductDossierEvent[]; modules?: Record<string, ProductDossierModule>; missingData?: string[]; }
export interface OnboardingQuestion { questionId: string; field: string; purpose: string; question: string; }
export interface OnboardingSessionState { sessionId: string; status: string; revision: number; missingData: string[]; answers: Record<string, { value: unknown; known: boolean; sourceType: string; sourceRef: string }>; products: Array<{ productId: string; asin: string | null; sku: string | null; sourceRef: string }>; sources: Array<{ sourceRef: string; mode: string; label: string | null; status: string }>; contradictions: Array<{ field: string; previous: Record<string, unknown>; current: Record<string, unknown> }>; }
export interface OnboardingPayload { session: OnboardingSessionState; questions: { status: string; questions: OnboardingQuestion[]; missingData: string[] }; persisted: boolean; availableProducts: ProductRow[]; preparedDiagnostic?: { status: string; commandId: string; missingData: string[]; blockingReasons: string[]; alternative?: string; tasksCreated: boolean } | null; }
export interface ListingDraft { productId: string; title: string; bulletPoints: string[]; description: string; backendSearchTerms: string; missingData: string[]; reviewWarnings: string[]; }
export interface ProductRequirements { status: string; productId: string; productType: string | null; requiredFields: string[]; missingFields: string[]; schemaVersion: string | null; evidenceId: string | null; checkedAt: string | null; validationScope: string | null; warnings: string[]; }
export interface EconomicInputs { price: string; unitCost: string; fees: string; shipping: string; taxes: string; packaging: string; currency: 'USD' | 'BRL'; observedOn: string; unit: 'per_item'; }
export interface EconomicSnapshot { status: string; inputs: EconomicInputs | null; result: { totalReportedCost: string | null; unitContribution: string | null; contributionPct: string | null; breakEvenAcosPct: string | null; warnings: string[] }; evidenceId: string | null; }
export interface IntegrationStatus { amazon: { configured: boolean; mode: string; writeMode: string; writeBlockers: string[]; lastImportAt: string | null; syncStatus: 'partial' | 'completed' | 'failed' | 'not_started' | string; hasMore: boolean; itemsSeen: number; lastErrorCode: string | null }; openai: { configured: boolean }; database: { connected: boolean }; }
export interface ApiReadiness { status: 'ready' | string; service: string; persistence: string; preflightStatus: string; writeEnabledByPolicy: boolean; }
export interface IntegrationVerificationResult { status: string; provider: string; errorCode?: string; httpStatus?: number | null; itemsSeen: number; sampleSkus: string[]; observedAt?: string; evidenceId?: string | null; externalMutation: boolean; }
export interface ProductRecommendation { area: 'ads' | 'custom' | string; status: string; rationale: string[]; blockers: string[]; requiredEvidence: string[]; evidenceRefs: string[]; nextStep: string; sideEffects: string[]; }
export interface AdsExposurePreviewResult { snapshot: Record<string, unknown>; freshness: Record<string, unknown>; source: string; externalMutation: boolean; formula: string; }
export interface UsageItem { id: string; taskId: string | null; agentId: string | null; units: string; currency: string | null; cost: string | null; costStatus: string; period: string | null; costAvailable: boolean; externalMutation: boolean; }
export interface UsageSummary { units: string; totalCost: string | null; currency: string | null; costStatus: string; costAvailable: boolean; missingCostCount: number; costDomain: string; adsExcluded: boolean; }
export interface UsagePage { items: UsageItem[]; summary: UsageSummary; permissions: Record<string, unknown>; externalMutation: boolean; }
export interface ReportPreviewResult { status: string; rowsCount: number; period: string | null; checksum: string | null; duplicate: boolean; previewRows: Array<Record<string, unknown>>; warnings: string[]; }
export interface ReportImportResult { status: string; evidenceId: string | null; rowsCount: number; acceptedCount: number; duplicate: boolean; checksum: string | null; period: string | null; warnings: string[]; errorLine?: number; errorCode?: string; }
export interface ProposalApprovalResult { status: string; proposalId: string; revision: number; }
export interface ApprovalDecision { id: string; proposalId: string; revision: number; payloadHash: string; decision: string; actorId: string | null; reason: string | null; createdAt: string | null; }
export interface ProposalEvidenceAttachment { proposalId: string; revision: number; evidenceIds: string[]; attachedCount: number; externalMutation: boolean; }
export interface DispatchCheckResult { status: string; externalExecution: boolean; approval: ApprovalDecision | null; }
export interface ReportHistoryItem { evidenceId: string; name: string; checksum: string | null; period: string | null; rowsCount: number; coverage: string; warnings: string[]; collectedAt: string | null; }
export interface ReportComparisonResult { status: string; reportId: string; context: Record<string, unknown>; period: Record<string, unknown>; metricRef: string; quality: Record<string, unknown>; comparison: Record<string, unknown>; evidenceRefs: string[]; coverage: string; limitations: string[]; causalClaim: boolean; externalMutation: string; }
export interface AuditEvent { id: string; actorId: string | null; actorType: string | null; action: string; objectType: string; objectId: string; result: string; correlationId: string | null; metadata: Record<string, unknown>; occurredAt: string | null; references: Array<{ id: string; access: string }>; }
export interface AuditPage { items: AuditEvent[]; nextCursor: string | null; coverage: string; }
export interface ApiExecution { id: string; proposalId: string; revision: number; payload: Record<string, unknown>; payloadHash: string; status: string; mode: string; idempotencyKey: string | null; sentAt: string | null; confirmedAt: string | null; externalReference: string | null; verification: Record<string, unknown>; version: number; createdAt: string | null; updatedAt: string | null; }
export interface PauseBarrier { operationId: string; accountId: string; marketplaceId: string; status: 'running' | 'requested' | 'paused' | string; generation: number; version: number; requestedBy: string | null; reason: string | null; requestedAt: string | null; pausedAt: string | null; resumedAt: string | null; }
export interface NotificationItem { id: string; eventId: string; eventType: string; severity: string; title: string; objectRef: string; occurredAt: string | null; read: boolean; readAt: string | null; deliveryStatus: string; deliveryAttempts: number; groupKey: string | null; evidenceRefs: string[]; version: number; }
export interface NotificationPage { items: NotificationItem[]; nextCursor: number | null; total: number; }
export interface NotificationPreferences { channels: Record<string, boolean>; requestedChannels: Record<string, boolean>; frequency: 'immediate' | 'digest' | 'off' | string; quietHours: Record<string, unknown>; pendingReasons: Array<Record<string, string>>; version: number; updatedAt: string | null; }
export interface NotificationDeliveryPreview { status: string; reason: string | null; notificationId: string; recipientId: string | null; channel: string; content: Record<string, unknown> | null; }
export interface NotificationDeliveryReconciliation { item: NotificationItem; reconciliation: { status: string; retry: boolean | string; notificationId: string }; }
export interface ExecutionExport { id: string; kind: string; payload: Record<string, unknown>; checksum: string; createdBy: string | null; expiresAt: string | null; createdAt: string | null; }
export interface ExecutionExportMetadata { id: string; kind: string; checksum: string; createdBy: string | null; expiresAt: string | null; createdAt: string | null; schema: string | null; itemCount: number; coverage: string; }
export interface ReportExportHandle { id: string; kind: string; checksum: string; expiresAt: string | null; }
export interface EvidenceUploadResult { id: string; filename: string; contentType: string; checksum: string; sizeBytes: number; classification: string; status: string; sourceType: string; }
export interface EvidenceDownloadResult { blob: Blob; filename: string; contentType: string; checksum: string | null; }
export interface KnowledgeRule { id: string; ruleRef: string; revision: number; supersedesId: string | null; sourceRef: string | null; sourceKind: 'official' | 'business' | 'inference' | string; consultedAt: string | null; scope: Record<string, string[]>; status: 'draft' | 'reviewed' | 'stale' | 'conflicting' | 'retired' | string; summary: string; supportRefs: string[]; affectedDecisions: string[]; reassessmentRequired: boolean; externalMutation: boolean; }
export interface IntegrationCapability { id: string; provider: string; objectType: string; source: string; readMode: string; writeMode: string; verificationMode: string; limitations: string[]; alternative: string | null; configured: boolean; }
export interface IntegrationCapabilitiesResult { items: IntegrationCapability[]; coverage: string; externalMutation: boolean; }
export interface PilotQualificationResult { status: string; qualified: boolean; blockers: string[]; evidenceRefs: string[]; externalMutation: boolean; raw: Record<string, unknown>; }
export interface PublicationAttempt { id: string; proposalId: string; revision: number; payload: Record<string, unknown>; payloadHash: string; status: string; externalReference: string | null; version: number; verification: Record<string, unknown>; createdAt: string | null; updatedAt: string | null; }
export interface OfferReadinessResult { status: string; productId: string; region: string; blockers: string[]; requiredEvidence: string[]; raw: Record<string, unknown>; }
export interface PricingScenariosResult { status: string; scenarios: Array<Record<string, unknown>>; warnings: string[]; evidenceId: string | null; raw: Record<string, unknown>; }
export interface CommercialChangeResult { status: string; proposedPrice: string; warnings: string[]; blockers: string[]; evidenceId: string | null; raw: Record<string, unknown>; }
export interface CustomReadinessResult { status: string; evidenceId: string | null; blockers: string[]; rationale: string[]; alternatives: string[]; raw: Record<string, unknown>; }
export interface CustomProposal { proposalId: string; productId: string; revision: number; status: string; modelVersion: string; ruleVersion: string | null; evidenceId: string | null; blockers: string[]; raw: Record<string, unknown>; }
export interface BudgetEnvelope { envelopeRef: string; periodStart: string; periodEnd: string; currency: string; version: number; status: string; limitAmount: string | null; observedSpend: string | null; reservedAmount: string | null; availableAmount: string | null; investmentReady: boolean; monitoringStatus: string | null; increaseBlocked: boolean; raw: Record<string, unknown>; }
export interface BudgetReservation { id: string; envelopeRef: string; reservationRef: string; amount: string; currency: string; status: string; version: number; externalReference: string | null; }
export interface LimitedTestResult { testId: string; status: string; evidenceId: string | null; warnings: string[]; raw: Record<string, unknown>; }
export interface AdsExposureReportResult { reportId: string; status: string; coverage: string; currency: string; campaigns: Array<Record<string, unknown>>; raw: Record<string, unknown>; }
export interface NotificationDeliveryEvent { id: string; channel: string; status: string; providerStatus: string | null; occurredAt: string | null; reason: string | null; raw: Record<string, unknown>; }
export interface AgentJob { id: string; caseId: string | null; taskId: string | null; specialty: string; agentVersion: string; status: string; steps: number; costStatus: string; usageEventId: string | null; version: number; result: Record<string, unknown>; error: Record<string, unknown> | null; createdAt: string | null; completedAt: string | null; }
export interface AccessGrant { id: string; userId: string; displayName: string; role: string; active: boolean; permissionsVersion: number; createdBy: string | null; revokedBy: string | null; revokedAt: string | null; version: number; issuedTokenOnce?: string; }
export interface AutonomyRuleItem { id: string; ruleRef: string; actionClass: string; minAmount: string; maxAmount: string; currency: string; status: string; revision: number; version: number; }
export interface OpsPosture { secretProvider: string; databaseConfigured: boolean; backupRestoreScriptReady: boolean; opsRunbookReady: boolean; workerDaemonReady: boolean; workerHeartbeatExists: boolean; workerHeartbeatFresh: boolean; agentLlmEnabled: boolean; llmCostPricingConfigured: boolean; spApiWritePolicyEnabled: boolean; a11yManualChecklistReady: boolean; auditRedactionActive: boolean; quarantineDownloadBlocked: boolean; rlsIsolationEnforced: boolean; pendingInfraItems: string[]; }
export interface DeploymentCapability { status: string; enabled?: boolean; read?: boolean; missing?: string[]; }
export interface DeploymentPreflight { status: string; missingRead: string[]; missingAuthority: string[]; writeEnabledByPolicy: boolean; missingWrite: string[]; secretsExposed: boolean; nextActions: string[]; llmEnabledByPolicy: boolean; llmConfigured: boolean; llmCostPricingConfigured: boolean; capabilities: Record<string, DeploymentCapability>; }
export interface OpsIncident { id: string; incidentId: string; severity: string; source: string; route: string; status: string; summary: string; escalationRequired: boolean; missingData: string[]; }
export interface OpsRestoreGate { id: string; backupRef: string; gateStatus: string; auditPreserved: boolean; blockers: string[]; }

type Json = Record<string, unknown>;
type FetchLike = (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>;

const record = (value: unknown): Json => value && typeof value === 'object' && !Array.isArray(value) ? value as Json : {};
const array = (value: unknown): unknown[] => Array.isArray(value) ? value : [];
const stringValue = (value: unknown, fallback = ''): string => typeof value === 'string' ? value : value == null ? fallback : String(value);
const nestedMessage = (value: unknown, fallback: string): string => { if (typeof value === 'string') return value; if (Array.isArray(value)) { const first = record(value[0]); const message = stringValue(first.msg ?? first.message, 'Solicitação inválida.'); const location = array(first.loc).map(String).join('.'); return location ? `${message} (${location})` : message; } const item = record(value); return stringValue(item.message ?? item.detail, fallback); };

function normalizeContext(value: unknown): OperationContext | null {
  const item = record(value);
  const accountId = stringValue(item.account_id ?? item.accountId);
  const marketplaceId = stringValue(item.marketplace_id ?? item.marketplaceId);
  if (!accountId || !marketplaceId) return null;
  return {
    id: stringValue(item.operation_id ?? item.operationId, `${accountId}:${marketplaceId}`),
    accountId,
    accountName: stringValue(item.account_name ?? item.accountName, accountId),
    marketplaceId,
    marketplaceName: stringValue(item.marketplace_name ?? item.marketplaceName, marketplaceId),
    currency: stringValue(item.currency, '—'),
    timezone: stringValue(item.timezone, 'UTC'),
    permission: (['read', 'operate', 'approve', 'admin'].includes(stringValue(item.permission)) ? stringValue(item.permission) : 'read') as OperationContext['permission'],
  };
}

function normalizeMetric(value: unknown): MetricValue | null {
  const item = record(value);
  const state = stringValue(item.state ?? item.quality_state ?? item.status, 'empty');
  const allowed = ['loading', 'ready', 'empty', 'error', 'stale', 'forbidden', 'partial'];
  const label = stringValue(item.label ?? item.name, 'Indicador');
  const period = stringValue(item.period, 'Período não informado');
  return {
    id: stringValue(item.id ?? item.metric_id, `${label}:${period}`),
    label,
    value: typeof item.value === 'number' ? item.value : null,
    formattedValue: typeof item.formatted_value === 'string' ? item.formatted_value : undefined,
    unit: stringValue(item.unit, '—'),
    state: (allowed.includes(state) ? state : 'empty') as MetricValue['state'],
    period,
    updatedAt: typeof item.updated_at === 'string' ? item.updated_at : typeof item.updatedAt === 'string' ? item.updatedAt : null,
    source: typeof item.source === 'string' ? item.source : null,
    definition: stringValue(item.definition ?? item.definition_id, 'Definição não informada'),
    coverage: typeof item.coverage === 'string' ? item.coverage : undefined,
    note: typeof item.note === 'string' ? item.note : undefined,
  };
}

function normalizeProduct(value: unknown): ProductRow | null {
  const item = record(value);
  const id = stringValue(item.id ?? item.product_id);
  if (!id) return null;
  const status = stringValue(item.state ?? item.status, 'unknown');
  return { id, name: stringValue(item.name ?? item.title, id), asin: stringValue(item.asin, '—'), sku: stringValue(item.sku, '—'), state: status === 'observed' || status === 'proposed' ? status : 'unknown', lastObserved: typeof item.last_observed === 'string' ? item.last_observed : typeof item.observed_at === 'string' ? item.observed_at : null, marketplaceId: stringValue(item.marketplace_id ?? item.marketplaceId, '—'), version: Number.isFinite(Number(item.version)) ? Number(item.version) : 1 };
}

function normalizeProductDossier(value: unknown): ProductDossier | null {
  const item = record(value);
  const product = normalizeProduct(item.product ?? item);
  if (!product) return null;
  const rawPlan = item.plan ? record(item.plan) : null;
  const plan: ProductDossierPlan | null = rawPlan ? {
    state: stringValue(rawPlan.state, 'unavailable'),
    owner: typeof rawPlan.owner === 'string' ? rawPlan.owner : null,
    nextAction: typeof rawPlan.next_action === 'string' ? rawPlan.next_action : typeof rawPlan.nextAction === 'string' ? rawPlan.nextAction : null,
    status: typeof rawPlan.status === 'string' ? rawPlan.status : null,
    missingData: array(rawPlan.missing_data ?? rawPlan.missingData).map(String),
  } : null;
  const cases: ProductDossierCase[] = array(item.cases).map((entry) => {
    const c = record(entry);
    return {
      caseId: stringValue(c.case_id ?? c.caseId),
      status: typeof c.status === 'string' ? c.status : null,
      owner: typeof c.owner === 'string' ? c.owner : null,
      nextAction: typeof c.next_action === 'string' ? c.next_action : typeof c.nextAction === 'string' ? c.nextAction : null,
      evidenceRefs: array(c.evidence_refs ?? c.evidenceRefs).map(String),
    };
  }).filter((entry) => Boolean(entry.caseId));
  const rawHistory = record(item.history);
  const historyEvents: ProductDossierEvent[] = array(rawHistory.events).map((entry) => {
    const ev = record(entry);
    return {
      eventId: stringValue(ev.event_id ?? ev.eventId),
      kind: stringValue(ev.kind, 'unknown'),
      occurredAt: typeof ev.occurred_at === 'string' ? ev.occurred_at : null,
      actor: typeof ev.actor === 'string' ? ev.actor : null,
      status: typeof ev.status === 'string' ? ev.status : null,
    };
  }).filter((entry) => Boolean(entry.eventId));
  const rawModules = record(item.modules);
  const modules: Record<string, ProductDossierModule> = {};
  for (const [key, modVal] of Object.entries(rawModules)) {
    const mod = record(modVal);
    modules[key] = {
      name: stringValue(mod.name, key),
      state: stringValue(mod.state, 'unavailable'),
      explanation: typeof mod.explanation === 'string' ? mod.explanation : null,
      metrics: mod.metrics && typeof mod.metrics === 'object' ? record(mod.metrics) : null,
      missingData: array(mod.missing_data ?? mod.missingData).map(String),
    };
  }
  const prodRecord = record(item.product);
  const ctxRecord = record(item.context);
  return {
    product,
    operationId: typeof item.operation_id === 'string' ? item.operation_id : typeof ctxRecord.operation_id === 'string' ? ctxRecord.operation_id : null,
    accountId: typeof item.account_id === 'string' ? item.account_id : typeof ctxRecord.account_id === 'string' ? ctxRecord.account_id : null,
    marketplaceId: typeof item.marketplace_id === 'string' ? item.marketplace_id : typeof ctxRecord.marketplace_id === 'string' ? ctxRecord.marketplace_id : null,
    currency: typeof item.currency === 'string' ? item.currency : typeof prodRecord.currency === 'string' ? prodRecord.currency : null,
    attributes: Object.keys(record(item.attributes)).length ? record(item.attributes) : record(prodRecord.attributes),
    observed: Object.keys(record(item.observed)).length ? record(item.observed) : record(prodRecord.observed),
    archived: Boolean(item.archived ?? prodRecord.archived),
    version: Number(item.version ?? prodRecord.version ?? 1),
    createdAt: typeof item.created_at === 'string' ? item.created_at : typeof prodRecord.created_at === 'string' ? prodRecord.created_at : null,
    updatedAt: typeof item.updated_at === 'string' ? item.updated_at : typeof prodRecord.updated_at === 'string' ? prodRecord.updated_at : null,
    plan,
    cases,
    historyEvents,
    modules: Object.keys(modules).length ? modules : undefined,
    missingData: array(item.missing_data ?? item.missingData).map(String),
  };
}

function normalizeOnboarding(value: unknown): OnboardingPayload {
  const item = record(value);
  const rawSession = record(item.session);
  const rawQuestions = record(item.questions);
  const rawAnswers = record(rawSession.answers);
  const answers: OnboardingSessionState['answers'] = {};
  for (const [k, v] of Object.entries(rawAnswers)) {
    const a = record(v);
    answers[k] = {
      value: a.value ?? null,
      known: Boolean(a.known),
      sourceType: stringValue(a.source_type ?? a.sourceType, 'provided'),
      sourceRef: stringValue(a.source_ref ?? a.sourceRef, 'operator_ui'),
    };
  }
  const rawPrepared = item.prepared_diagnostic ? record(item.prepared_diagnostic) : null;
  return {
    session: {
      sessionId: stringValue(rawSession.session_id ?? rawSession.sessionId, 'default'),
      status: stringValue(rawSession.status, 'draft'),
      revision: Number(rawSession.revision ?? 1),
      missingData: array(rawSession.missing_data ?? rawSession.missingData).map(String),
      answers,
      products: array(rawSession.products).map((entry) => {
        const p = record(entry);
        return {
          productId: stringValue(p.product_id ?? p.productId),
          asin: typeof p.asin === 'string' ? p.asin : null,
          sku: typeof p.sku === 'string' ? p.sku : null,
          sourceRef: stringValue(p.source_ref ?? p.sourceRef),
        };
      }).filter((p) => Boolean(p.productId)),
      sources: array(rawSession.sources).map((entry) => {
        const s = record(entry);
        return {
          sourceRef: stringValue(s.source_ref ?? s.sourceRef),
          mode: stringValue(s.mode, 'assisted'),
          label: typeof s.label === 'string' ? s.label : null,
          status: stringValue(s.status, 'available'),
        };
      }).filter((s) => Boolean(s.sourceRef)),
      contradictions: array(rawSession.contradictions).map((entry) => {
        const c = record(entry);
        return { field: stringValue(c.field), previous: record(c.previous), current: record(c.current) };
      }).filter((c) => Boolean(c.field)),
    },
    questions: {
      status: stringValue(rawQuestions.status, 'questions_required'),
      questions: array(rawQuestions.questions).map((entry) => {
        const q = record(entry);
        return {
          questionId: stringValue(q.question_id ?? q.questionId),
          field: stringValue(q.field),
          purpose: stringValue(q.purpose, 'fill_missing_data'),
          question: stringValue(q.question),
        };
      }).filter((q) => Boolean(q.field)),
      missingData: array(rawQuestions.missing_data ?? rawQuestions.missingData).map(String),
    },
    persisted: Boolean(item.persisted),
    availableProducts: array(item.available_products ?? item.availableProducts).map(normalizeProduct).filter((p): p is ProductRow => Boolean(p)),
    preparedDiagnostic: rawPrepared ? {
      status: stringValue(rawPrepared.status, 'waiting_data'),
      commandId: stringValue(rawPrepared.command_id ?? rawPrepared.commandId),
      missingData: array(rawPrepared.missing_data ?? rawPrepared.missingData).map(String),
      blockingReasons: array(rawPrepared.blocking_reasons ?? rawPrepared.blockingReasons).map(String),
      alternative: typeof rawPrepared.alternative === 'string' ? rawPrepared.alternative : undefined,
      tasksCreated: Boolean(rawPrepared.tasks_created ?? rawPrepared.tasksCreated),
    } : null,
  };
}

function normalizeEvidence(value: unknown): EvidenceRef | null {
  if (typeof value === 'string' && value.trim()) return { id: value, title: value, revision: 'unknown', source: 'Referência de evidência', access: 'unavailable', observedAt: null };
  const item = record(value);
  const id = stringValue(item.id ?? item.ref ?? item.evidence_id);
  if (!id) return null;
  let metadata = record(item.metadata);
  if (Object.keys(metadata).length === 0 && typeof item.excerpt === 'string') { try { metadata = record(JSON.parse(item.excerpt)); } catch { metadata = {}; } }
  const access = stringValue(item.access ?? item.access_state, 'unavailable');
  const rawLocator = record(item.locator ?? metadata.locator);
  const locator = (typeof rawLocator.label === 'string' || typeof rawLocator.section === 'string' || typeof rawLocator.anchor === 'string' || Number.isFinite(Number(rawLocator.page)) || Number.isFinite(Number(rawLocator.line)) || Number.isFinite(Number(rawLocator.offset)))
    ? { ...(typeof rawLocator.label === 'string' ? { label: rawLocator.label } : {}), ...(typeof rawLocator.section === 'string' ? { section: rawLocator.section } : {}), ...(typeof rawLocator.anchor === 'string' ? { anchor: rawLocator.anchor } : {}), ...(Number.isFinite(Number(rawLocator.page)) ? { page: Number(rawLocator.page) } : {}), ...(Number.isFinite(Number(rawLocator.line)) ? { line: Number(rawLocator.line) } : {}), ...(Number.isFinite(Number(rawLocator.offset)) ? { offset: Number(rawLocator.offset) } : {}) }
    : undefined;
  return { id, title: stringValue(item.title ?? item.name, id), revision: stringValue(item.revision ?? item.version, 'unknown'), source: stringValue(item.source, 'Origem não informada'), access: (['available', 'forbidden', 'unavailable', 'quarantined'].includes(access) ? access : 'unavailable') as EvidenceRef['access'], observedAt: typeof item.observed_at === 'string' ? item.observed_at : null, excerpt: typeof item.excerpt === 'string' ? item.excerpt : undefined, excerptHighlight: typeof item.excerpt_highlight === 'string' ? item.excerpt_highlight : typeof metadata.excerpt_highlight === 'string' ? metadata.excerpt_highlight : undefined, locator, caseId: typeof item.case_id === 'string' ? item.case_id : typeof metadata.case_id === 'string' ? metadata.case_id : undefined, verificationResult: typeof item.verification_result === 'string' ? item.verification_result : typeof metadata.verification_result === 'string' ? metadata.verification_result : undefined };
}

function normalizeProposal(value: unknown): ProposalRevision | null {
  const item = record(value);
  const proposalId = stringValue(item.proposal_id ?? item.proposalId ?? item.id);
  if (!proposalId) return null;
  const status = stringValue(item.status, 'pending');
  const payloadObj = record(item.payload);
  const afterObj = record(item.after ?? item.desired ?? payloadObj.draft ?? payloadObj);
  const policyObj = record(item.policy ?? item.policy_gate);
  const rawBase = item.base_version ?? item.baseVersion ?? payloadObj.base_version ?? payloadObj.baseVersion ?? afterObj.base_version ?? afterObj.baseVersion;
  const baseVersion = typeof rawBase === 'string' && rawBase.trim()
    ? rawBase.trim()
    : typeof rawBase === 'number' && Number.isFinite(rawBase)
      ? String(rawBase)
      : undefined;
  const rawCost = stringValue(item.cost_status ?? item.costStatus ?? payloadObj.cost_status ?? payloadObj.costStatus ?? afterObj.cost_status ?? afterObj.costStatus);
  const costStatus = (rawCost === 'known' || rawCost === 'estimated' || rawCost === 'unknown')
    ? rawCost
    : undefined;
  const rawPolicy = item.policy_blocked_reason ?? item.policyBlockedReason ?? payloadObj.policy_blocked_reason ?? payloadObj.policyBlockedReason ?? policyObj.blocked_reason ?? policyObj.reason;
  const policyBlockedReason = typeof rawPolicy === 'string' && rawPolicy.trim() ? rawPolicy.trim() : undefined;
  return {
    proposalId,
    revision: Number(item.revision ?? item.version ?? 1),
    payloadHash: stringValue(item.payload_hash ?? item.payloadHash, 'not-provided'),
    status: (['draft', 'pending', 'approved', 'rejected', 'changes_requested', 'expired', 'superseded'].includes(status) ? status : 'pending') as ProposalRevision['status'],
    before: record(item.before ?? item.observed) as Record<string, string>,
    after: record(item.after ?? item.desired) as Record<string, string>,
    evidence: array(item.evidence ?? item.evidence_refs).map(normalizeEvidence).filter((item): item is EvidenceRef => Boolean(item)),
    canDecide: Boolean(item.can_decide ?? item.canDecide),
    ...(baseVersion ? { baseVersion } : {}),
    ...(costStatus ? { costStatus } : {}),
    ...(policyBlockedReason ? { policyBlockedReason } : {}),
  };
}

function normalizeApproval(value: unknown): ApprovalDecision | null {
  const item = record(value); const id = stringValue(item.id ?? item.decision_id); const proposalId = stringValue(item.proposal_id ?? item.proposalId); if (!id || !proposalId) return null;
  return { id, proposalId, revision: Number(item.revision ?? 1), payloadHash: stringValue(item.payload_hash ?? item.payloadHash, 'not-provided'), decision: stringValue(item.decision, 'unknown'), actorId: typeof item.actor_id === 'string' ? item.actor_id : null, reason: typeof item.reason === 'string' ? item.reason : null, createdAt: typeof item.created_at === 'string' ? item.created_at : null };
}

function normalizeReportHistory(value: unknown): ReportHistoryItem | null { const item = record(value); const evidenceId = stringValue(item.evidence_id ?? item.evidenceId); if (!evidenceId) return null; const period = record(item.period); const periodText = typeof item.period === 'string' ? item.period : period.start || period.end ? `${stringValue(period.start, 'início não informado')} a ${stringValue(period.end, 'fim não informado')}` : null; return { evidenceId, name: stringValue(item.name, evidenceId), checksum: typeof item.checksum === 'string' ? item.checksum : null, period: periodText, rowsCount: Number(item.rows_count ?? item.rowsCount ?? 0), coverage: stringValue(item.coverage, 'unknown'), warnings: array(item.warnings).map(String), collectedAt: typeof item.collected_at === 'string' ? item.collected_at : null }; }
function normalizeReportComparison(value: unknown): ReportComparisonResult { const item = record(value); return { status: stringValue(item.status, 'unknown'), reportId: stringValue(item.report_id ?? item.reportId), context: record(item.context), period: record(item.period), metricRef: stringValue(item.metric_ref ?? item.metricRef), quality: record(item.quality), comparison: record(item.comparison), evidenceRefs: array(item.evidence_refs ?? item.evidenceRefs).map(String), coverage: stringValue(item.coverage, 'unknown'), limitations: array(item.limitations).map(String), causalClaim: Boolean(item.causal_claim ?? item.causalClaim), externalMutation: stringValue(item.external_mutation ?? item.externalMutation, 'unknown') }; }
function normalizeUsage(value: unknown): UsageItem | null { const item = record(value); const id = stringValue(item.id); if (!id) return null; return { id, taskId: typeof item.task_id === 'string' ? item.task_id : null, agentId: typeof item.agent_id === 'string' ? item.agent_id : null, units: stringValue(item.units, '0'), currency: typeof item.currency === 'string' ? item.currency : null, cost: typeof item.cost === 'string' || typeof item.cost === 'number' ? String(item.cost) : null, costStatus: stringValue(item.cost_status, 'unknown'), period: typeof item.period === 'string' ? item.period : null, costAvailable: Boolean(item.cost_available ?? item.cost != null), externalMutation: Boolean(item.external_mutation) }; }

function normalizeAudit(value: unknown): AuditEvent | null { const item = record(value); const id = stringValue(item.id ?? item.event_id); if (!id) return null; return { id, actorId: typeof item.actor_id === 'string' ? item.actor_id : null, actorType: typeof item.actor_type === 'string' ? item.actor_type : null, action: stringValue(item.action, 'unknown'), objectType: stringValue(item.object_type, 'unknown'), objectId: stringValue(item.object_id, 'unknown'), result: stringValue(item.result, 'unknown'), correlationId: typeof item.correlation_id === 'string' ? item.correlation_id : null, metadata: record(item.metadata), occurredAt: typeof item.occurred_at === 'string' ? item.occurred_at : null, references: array(item.references).map((reference) => { const ref = record(reference); return { id: stringValue(ref.id), access: stringValue(ref.access, 'unavailable') }; }).filter((reference) => Boolean(reference.id)) }; }

function normalizeExecution(value: unknown): ApiExecution | null { const item = record(value); const id = stringValue(item.id ?? item.execution_id); const proposalId = stringValue(item.proposal_id ?? item.proposalId); if (!id || !proposalId) return null; return { id, proposalId, revision: Number(item.revision ?? 1), payload: record(item.payload), payloadHash: stringValue(item.payload_hash ?? item.payloadHash, 'not-provided'), status: stringValue(item.status, 'unknown'), mode: stringValue(item.mode, 'unknown'), idempotencyKey: typeof item.idempotency_key === 'string' ? item.idempotency_key : null, sentAt: typeof item.sent_at === 'string' ? item.sent_at : null, confirmedAt: typeof item.confirmed_at === 'string' ? item.confirmed_at : null, externalReference: typeof item.external_reference === 'string' ? item.external_reference : null, verification: record(item.verification), version: Number(item.version ?? 1), createdAt: typeof item.created_at === 'string' ? item.created_at : null, updatedAt: typeof item.updated_at === 'string' ? item.updated_at : null }; }

function normalizeTask(value: unknown): ApiTask | null {
  const item = record(value); const id = stringValue(item.id ?? item.task_id); if (!id) return null;
  return { id, title: stringValue(item.title ?? item.goal, id), status: stringValue(item.status, 'unknown'), assignee: typeof item.assignee === 'string' ? item.assignee : undefined, criterion: typeof item.criterion === 'string' ? item.criterion : undefined, caseId: typeof item.case_id === 'string' ? item.case_id : undefined, priority: Number(item.priority ?? 0), dependsOn: array(item.depends_on ?? item.dependsOn).map(String), version: Number(item.version ?? 1) };
}

function normalizeCase(value: unknown): ApiCase | null {
  const item = record(value); const id = stringValue(item.id ?? item.case_id); if (!id) return null;
  return { id, title: stringValue(item.title ?? item.objective ?? item.report, id), status: stringValue(item.status, 'unknown'), hypothesis: typeof item.hypothesis === 'string' ? item.hypothesis : undefined, report: typeof item.report === 'string' ? item.report : undefined, nextAction: typeof item.next_action === 'string' ? item.next_action : undefined, version: Number(item.version ?? 1), verified: Boolean(item.verified) };
}

function decimalText(value: unknown): string | null { return typeof value === 'string' || typeof value === 'number' ? String(value) : null; }
function normalizeEconomics(value: unknown, context: OperationContext): EconomicSnapshot {
  const item = record(value); const rawInputs = record(item.inputs); const rawResult = record(item.result);
  const currency = stringValue(rawInputs.currency, context.currency).toUpperCase() === 'USD' ? 'USD' : 'BRL';
  return { status: stringValue(item.status, 'unknown'), inputs: Object.keys(rawInputs).length ? { price: stringValue(rawInputs.price), unitCost: stringValue(rawInputs.unit_cost ?? rawInputs.unitCost), fees: stringValue(rawInputs.fees), shipping: stringValue(rawInputs.shipping), taxes: stringValue(rawInputs.taxes), packaging: stringValue(rawInputs.packaging), currency, observedOn: stringValue(rawInputs.observed_on ?? rawInputs.observedOn), unit: 'per_item' } : null, result: { totalReportedCost: decimalText(rawResult.total_reported_cost ?? rawResult.totalReportedCost), unitContribution: decimalText(rawResult.unit_contribution ?? rawResult.unitContribution), contributionPct: decimalText(rawResult.contribution_pct ?? rawResult.contributionPct), breakEvenAcosPct: decimalText(rawResult.break_even_acos_pct ?? rawResult.breakEvenAcosPct), warnings: array(rawResult.warnings ?? item.warnings).map(String) }, evidenceId: typeof item.evidence_id === 'string' ? item.evidence_id : null };
}
function normalizePause(value: unknown, context: OperationContext): PauseBarrier {
  const item = record(value);
  return { operationId: stringValue(item.operation_id ?? item.operationId, context.id), accountId: stringValue(item.account_id ?? item.accountId, context.accountId), marketplaceId: stringValue(item.marketplace_id ?? item.marketplaceId, context.marketplaceId), status: stringValue(item.status, 'running'), generation: Number(item.generation ?? 0), version: Number(item.version ?? 1), requestedBy: typeof item.requested_by === 'string' ? item.requested_by : null, reason: typeof item.reason === 'string' ? item.reason : null, requestedAt: typeof item.requested_at === 'string' ? item.requested_at : null, pausedAt: typeof item.paused_at === 'string' ? item.paused_at : null, resumedAt: typeof item.resumed_at === 'string' ? item.resumed_at : null };
}
function normalizeNotification(value: unknown): NotificationItem | null { const item = record(value); const id = stringValue(item.id); if (!id) return null; return { id, eventId: stringValue(item.event_id ?? item.eventId), eventType: stringValue(item.event_type ?? item.eventType, 'unknown'), severity: stringValue(item.severity, 'notice'), title: stringValue(item.title, 'Aviso'), objectRef: stringValue(item.object_ref ?? item.objectRef, 'referência não informada'), occurredAt: typeof item.occurred_at === 'string' ? item.occurred_at : null, read: Boolean(item.read), readAt: typeof item.read_at === 'string' ? item.read_at : null, deliveryStatus: stringValue(item.delivery_status ?? item.deliveryStatus, 'internal'), deliveryAttempts: Number(item.delivery_attempts ?? item.deliveryAttempts ?? 0), groupKey: typeof item.group_key === 'string' ? item.group_key : null, evidenceRefs: array(item.evidence_refs ?? item.evidenceRefs).map(String), version: Number(item.version ?? 1) }; }
function normalizeNotificationPreferences(value: unknown): NotificationPreferences { const item = record(value); return { channels: record(item.channels) as Record<string, boolean>, requestedChannels: record(item.requested_channels ?? item.requestedChannels) as Record<string, boolean>, frequency: stringValue(item.frequency, 'immediate'), quietHours: record(item.quiet_hours ?? item.quietHours), pendingReasons: array(item.pending_reasons ?? item.pendingReasons).map(record).map((reason) => Object.fromEntries(Object.entries(reason).map(([key, entry]) => [key, String(entry)]))), version: Number(item.version ?? 0), updatedAt: typeof item.updated_at === 'string' ? item.updated_at : typeof item.updatedAt === 'string' ? item.updatedAt : null }; }

export class ApiClient {
  private readonly baseUrl: string;
  private readonly fetcher: FetchLike;
  private token: string | null = null;

  constructor(baseUrl = '/api', fetcher: FetchLike = (input, init) => globalThis.fetch(input, init)) { this.baseUrl = baseUrl.replace(/\/$/, ''); this.fetcher = fetcher; }

  clearSession() { this.token = null; }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    headers.set('Accept', 'application/json');
    if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
    if (this.token) headers.set('Authorization', `Bearer ${this.token}`);
    let response: Response;
    const fetcher = this.fetcher;
    try { response = await fetcher(`${this.baseUrl}${path}`, { ...init, headers }); }
    catch { throw new ApiError('Serviço indisponível. Nenhum dado foi alterado.', 0, 'offline'); }
    let payload: unknown = null;
    try { payload = await response.json(); } catch { payload = null; }
    if (!response.ok) { const body = record(payload); const nestedError = record(body.error ?? body.detail); const fallback = response.status === 401 ? 'Sessão não autorizada.' : 'A solicitação foi recusada.'; const details = record(nestedError.details ?? body.details); throw new ApiError(nestedMessage(body.message ?? body.detail ?? body.error, fallback), response.status, stringValue(nestedError.code ?? body.code, `http_${response.status}`), typeof nestedError.line === 'number' ? nestedError.line : typeof body.error_line === 'number' ? body.error_line : undefined, Object.keys(details).length ? details : undefined); }
    return payload as T;
  }

  async login(authorityToken: string): Promise<ApiSession> {
    const clean = authorityToken.trim();
    if (!clean) throw new ApiError('Informe a chave de acesso para conectar.', 400, 'token_required');
    const payload = record(await this.request<unknown>('/session', { method: 'POST', body: JSON.stringify({ authority_token: clean }) }));
    const token = stringValue(payload.session_token ?? payload.token, clean);
    this.token = token;
    const contexts = array(payload.contexts ?? payload.allowed_contexts).map(normalizeContext).filter((item): item is OperationContext => Boolean(item));
    return { userId: stringValue(payload.user_id ?? payload.userId, 'authenticated-user'), displayName: stringValue(payload.display_name ?? payload.displayName, 'Usuário autenticado'), token, contexts };
  }

  async readiness(): Promise<ApiReadiness> { const payload = record(await this.request<unknown>('/ready')); return { status: stringValue(payload.status, 'unknown'), service: stringValue(payload.service, 'team-amazon-api'), persistence: stringValue(payload.persistence, 'unknown'), preflightStatus: stringValue(payload.preflight_status ?? payload.preflightStatus, 'unknown'), writeEnabledByPolicy: Boolean(payload.write_enabled_by_policy ?? payload.writeEnabledByPolicy) }; }

  async contexts(): Promise<OperationContext[]> { const payload = record(await this.request<unknown>('/context')); return array(payload.contexts ?? payload.items ?? payload).map(normalizeContext).filter((item): item is OperationContext => Boolean(item)); }
  async availableContexts(context: OperationContext): Promise<OperationContext[]> { const payload = record(await this.request<unknown>(`/contexts/available${this.scope(context)}`)); return array(payload.items ?? payload.contexts ?? payload).map(normalizeContext).filter((item): item is OperationContext => Boolean(item)); }
  async registerContext(context: OperationContext, input: { accountId: string; marketplaceId: string; accountName: string; marketplaceName: string; currency?: string; timezone?: string; language?: string }): Promise<OperationContext> {
    const target: OperationContext = { ...context, id: context.id, accountId: input.accountId.trim(), marketplaceId: input.marketplaceId.trim(), accountName: input.accountName.trim(), marketplaceName: input.marketplaceName.trim(), currency: input.currency?.trim() || context.currency, timezone: input.timezone?.trim() || context.timezone, permission: context.permission };
    const payload = record(await this.request<unknown>('/contexts', { method: 'POST', body: JSON.stringify({ context: { operation_id: target.id, account_id: target.accountId, marketplace_id: target.marketplaceId, currency: target.currency, timezone: target.timezone }, account_name: target.accountName, marketplace_name: target.marketplaceName, language: input.language?.trim() || 'en_US' }) }));
    const saved = normalizeContext(payload.context ?? payload);
    if (!saved) throw new ApiError('O serviço não retornou o contexto registrado.', 502, 'invalid_response');
    return { ...saved, permission: context.permission };
  }

  private scope(context: OperationContext): string { return `?account_id=${encodeURIComponent(context.accountId)}&marketplace_id=${encodeURIComponent(context.marketplaceId)}&operation_id=${encodeURIComponent(context.id)}`; }

  async dashboard(context: OperationContext): Promise<OperationalData> {
    const payload = record(await this.request<unknown>(`/dashboard${this.scope(context)}`));
    return { metrics: array(payload.cards ?? payload.metrics).map(normalizeMetric).filter((item): item is MetricValue => Boolean(item)), products: array(payload.products).map(normalizeProduct).filter((item): item is ProductRow => Boolean(item)), evidence: array(payload.evidence).map(normalizeEvidence).filter((item): item is EvidenceRef => Boolean(item)), cases: array(payload.cases ?? record(payload.queues).cases).map(normalizeCase).filter((item): item is ApiCase => Boolean(item)), tasks: array(payload.tasks ?? record(payload.queues).tasks).map(normalizeTask).filter((item): item is ApiTask => Boolean(item)), proposals: array(payload.proposals ?? record(payload.queues).proposals).map(normalizeProposal).filter((item): item is ProposalRevision => Boolean(item)), generatedAt: typeof payload.generated_at === 'string' ? payload.generated_at : null };
  }

  async integrationStatus(context: OperationContext): Promise<IntegrationStatus> { const payload = record(await this.request<unknown>(`/integrations/status${this.scope(context)}`)); const amazon = record(payload.amazon); const openai = record(payload.openai); const database = record(payload.database); return { amazon: { configured: Boolean(amazon.configured), mode: stringValue(amazon.mode, 'unknown'), writeMode: stringValue(amazon.write_mode, 'not_supported'), writeBlockers: array(amazon.write_blockers).map(String), lastImportAt: typeof amazon.last_import_at === 'string' ? amazon.last_import_at : null, syncStatus: stringValue(amazon.sync_status, 'not_started'), hasMore: Boolean(amazon.has_more), itemsSeen: Number(amazon.items_seen ?? 0), lastErrorCode: typeof amazon.last_error_code === 'string' ? amazon.last_error_code : null }, openai: { configured: Boolean(openai.configured) }, database: { connected: Boolean(database.connected) } }; }

  async notifications(context: OperationContext, options: { unread?: boolean; severity?: string; eventType?: string; cursor?: number; limit?: number } = {}): Promise<NotificationPage> { const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId }); if (options.unread) query.set('unread', 'true'); if (options.severity) query.set('severity', options.severity); if (options.eventType) query.set('event_type', options.eventType); if (options.cursor != null) query.set('cursor', String(options.cursor)); if (options.limit) query.set('limit', String(options.limit)); const payload = record(await this.request<unknown>(`/notifications?${query.toString()}`)); return { items: array(payload.items).map(normalizeNotification).filter((item): item is NotificationItem => Boolean(item)), nextCursor: typeof payload.next_cursor === 'number' ? payload.next_cursor : null, total: Number(payload.total ?? 0) }; }

  async markNotificationRead(context: OperationContext, notificationId: string, expectedVersion?: number): Promise<NotificationItem> { const payload = await this.request<unknown>(`/notifications/${encodeURIComponent(notificationId)}/read`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, expected_version: expectedVersion }) }); const item = normalizeNotification(payload); if (!item) throw new ApiError('O serviço não retornou a notificação atualizada.', 502, 'invalid_response'); return item; }
  async prepareNotificationDelivery(context: OperationContext, notificationId: string, channel: string): Promise<NotificationDeliveryPreview> { const payload = record(await this.request<unknown>(`/notifications/${encodeURIComponent(notificationId)}/delivery-preview`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, channel }) })); const content = payload.content == null ? null : record(payload.content); return { status: stringValue(payload.status, 'unknown'), reason: typeof payload.reason === 'string' ? payload.reason : null, notificationId: stringValue(payload.notification_id ?? payload.notificationId, notificationId), recipientId: typeof payload.recipient_id === 'string' ? payload.recipient_id : null, channel: stringValue(payload.channel, channel), content }; }
  async reconcileNotificationDelivery(context: OperationContext, notificationId: string, providerStatus: string | null, expectedVersion?: number): Promise<NotificationDeliveryReconciliation> { const payload = record(await this.request<unknown>(`/notifications/${encodeURIComponent(notificationId)}/delivery-reconcile`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, provider_status: providerStatus, expected_version: expectedVersion }) })); const item = normalizeNotification(payload); if (!item) throw new ApiError('O serviço não retornou a notificação reconciliada.', 502, 'invalid_response'); const reconciliation = record(payload.reconciliation); return { item, reconciliation: { status: stringValue(reconciliation.status, item.deliveryStatus), retry: typeof reconciliation.retry === 'boolean' || typeof reconciliation.retry === 'string' ? reconciliation.retry : 'reconcile_first', notificationId: stringValue(reconciliation.notification_id ?? reconciliation.notificationId, notificationId) } }; }

  async notificationPreferences(context: OperationContext): Promise<NotificationPreferences> { return normalizeNotificationPreferences(await this.request<unknown>(`/notifications/preferences${this.scope(context)}`)); }

  async updateNotificationPreferences(context: OperationContext, input: { channels: Record<string, boolean>; frequency: string; quietHours: Record<string, unknown>; expectedVersion?: number }): Promise<NotificationPreferences> { const payload = await this.request<unknown>('/notifications/preferences', { method: 'PUT', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, channels: input.channels, frequency: input.frequency, quiet_hours: input.quietHours, expected_version: input.expectedVersion }) }); return normalizeNotificationPreferences(payload); }

  async createExecutionExport(context: OperationContext, ttlSeconds = 900, idempotencyKey: string = crypto.randomUUID()): Promise<{ id: string; kind: string; checksum: string; expiresAt: string | null; itemCount: number }> { const payload = record(await this.request<unknown>('/exports/executions', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, ttl_seconds: ttlSeconds, idempotency_key: idempotencyKey }) })); return { id: stringValue(payload.id), kind: stringValue(payload.kind, 'executions'), checksum: stringValue(payload.checksum), expiresAt: typeof payload.expires_at === 'string' ? payload.expires_at : null, itemCount: array(record(payload.payload).items).length }; }

  async createReportExport(context: OperationContext, report: Record<string, unknown>, ttlSeconds = 900, idempotencyKey: string = crypto.randomUUID()): Promise<ReportExportHandle> { const payload = record(await this.request<unknown>('/exports/reports', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, report, ttl_seconds: ttlSeconds, idempotency_key: idempotencyKey }) })); const id = stringValue(payload.id); if (!id) throw new ApiError('O serviço não retornou a exportação do relatório.', 502, 'invalid_response'); return { id, kind: stringValue(payload.kind, 'reports'), checksum: stringValue(payload.checksum), expiresAt: typeof payload.expires_at === 'string' ? payload.expires_at : null }; }

  async getExecutionExport(context: OperationContext, exportId: string): Promise<ExecutionExport> { const payload = record(await this.request<unknown>(`/exports/${encodeURIComponent(exportId)}${this.scope(context)}`)); const id = stringValue(payload.id); if (!id) throw new ApiError('O serviço não retornou a exportação.', 502, 'invalid_response'); return { id, kind: stringValue(payload.kind, 'executions'), payload: record(payload.payload), checksum: stringValue(payload.checksum), createdBy: typeof payload.created_by === 'string' ? payload.created_by : null, expiresAt: typeof payload.expires_at === 'string' ? payload.expires_at : null, createdAt: typeof payload.created_at === 'string' ? payload.created_at : null }; }

  async getExecutionExportMetadata(context: OperationContext, exportId: string): Promise<ExecutionExportMetadata> { const payload = record(await this.request<unknown>(`/exports/${encodeURIComponent(exportId)}/metadata${this.scope(context)}`)); const id = stringValue(payload.id); if (!id) throw new ApiError('O serviço não retornou os metadados da exportação.', 502, 'invalid_response'); return { id, kind: stringValue(payload.kind, 'executions'), checksum: stringValue(payload.checksum), createdBy: typeof payload.created_by === 'string' ? payload.created_by : null, expiresAt: typeof payload.expires_at === 'string' ? payload.expires_at : null, createdAt: typeof payload.created_at === 'string' ? payload.created_at : null, schema: typeof payload.schema === 'string' ? payload.schema : null, itemCount: Number(payload.item_count ?? 0), coverage: stringValue(payload.coverage, 'unknown') }; }

  async pauseState(context: OperationContext): Promise<PauseBarrier> { return normalizePause(await this.request<unknown>(`/pause${this.scope(context)}`), context); }

  async requestPause(context: OperationContext, reason: string): Promise<PauseBarrier> { return normalizePause(await this.request<unknown>('/pause/request', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, reason }) }), context); }

  async confirmPause(context: OperationContext, expectedVersion: number): Promise<PauseBarrier> { return normalizePause(await this.request<unknown>('/pause/confirm', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, expected_version: expectedVersion }) }), context); }

  async resumePause(context: OperationContext, expectedVersion: number): Promise<PauseBarrier> { return normalizePause(await this.request<unknown>('/pause/resume', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, expected_version: expectedVersion }) }), context); }

  async products(context: OperationContext, search = ''): Promise<ProductRow[]> { const payload = record(await this.request<unknown>(`/products${this.scope(context)}&search=${encodeURIComponent(search)}`)); return array(payload.items ?? payload.products ?? payload).map(normalizeProduct).filter((item): item is ProductRow => Boolean(item)); }
  async productsPage(context: OperationContext, options: { cursor?: string; limit?: number; search?: string; filterField?: 'name' | 'asin' | 'sku' | 'state'; filterOperator?: 'contains' | 'equals' | 'gt' } = {}): Promise<{ items: ProductRow[]; nextCursor: string | null; total: number }> {
    const query = new URLSearchParams(this.scope(context).slice(1));
    if (options.cursor) query.set('cursor', options.cursor);
    if (options.search) query.set('search', options.search);
    if (options.filterField) query.set('filter_field', options.filterField);
    if (options.filterOperator) query.set('filter_operator', options.filterOperator);
    query.set('limit', String(options.limit ?? 50));
    const payload = record(await this.request<unknown>(`/products?${query.toString()}`));
    return { items: array(payload.items).map(normalizeProduct).filter((item): item is ProductRow => Boolean(item)), nextCursor: typeof payload.next_cursor === 'string' ? payload.next_cursor : null, total: Number(payload.total ?? 0) };
  }

  async caseDetail(context: OperationContext, caseId: string): Promise<ApiCase> { const payload = await this.request<unknown>(`/cases/${encodeURIComponent(caseId)}${this.scope(context)}`); const item = normalizeCase(payload); if (!item) throw new ApiError('O serviço não retornou um caso válido.', 502, 'invalid_response'); return item; }

  async transitionCase(context: OperationContext, caseId: string, status: string, expectedVersion: number, evidence = false, evidenceRefs: string[] = [], followUp?: Record<string, unknown>): Promise<ApiCase> { const payload = await this.request<unknown>(`/cases/${encodeURIComponent(caseId)}/transition`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, target_status: status, expected_version: expectedVersion, evidence_refs: evidenceRefs, ...(followUp ? { follow_up: followUp } : {}) }) }); const item = normalizeCase(payload); if (!item) throw new ApiError('O serviço não retornou o caso atualizado.', 502, 'invalid_response'); return item; }

  async productDetail(context: OperationContext, productId: string): Promise<ProductDossier> { const payload = await this.request<unknown>(`/products/${encodeURIComponent(productId)}${this.scope(context)}`); const dossier = normalizeProductDossier(payload); if (!dossier) throw new ApiError('O serviço não retornou um dossiê de produto válido.', 502, 'invalid_response'); return dossier; }

  async productDossier(context: OperationContext, productId: string): Promise<ProductDossier> { const payload = await this.request<unknown>(`/products/${encodeURIComponent(productId)}/dossier${this.scope(context)}`); const dossier = normalizeProductDossier(payload); if (!dossier) throw new ApiError('O serviço não retornou um dossiê de produto válido.', 502, 'invalid_response'); return dossier; }

  async onboarding(context: OperationContext): Promise<OnboardingPayload> { return normalizeOnboarding(await this.request<unknown>(`/onboarding${this.scope(context)}`)); }

  async saveOnboardingAnswer(context: OperationContext, input: { field: string; value: unknown; sourceType?: string; sourceRef?: string; expectedRevision: number }): Promise<OnboardingPayload> { return normalizeOnboarding(await this.request<unknown>('/onboarding/answer', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, field: input.field, value: input.value, source_type: input.sourceType ?? 'provided', source_ref: input.sourceRef ?? 'operator_ui', expected_revision: input.expectedRevision }) })); }

  async addOnboardingProduct(context: OperationContext, input: { productId: string; asin?: string | null; sku?: string | null; sourceRef?: string; expectedRevision: number }): Promise<OnboardingPayload> { return normalizeOnboarding(await this.request<unknown>('/onboarding/products', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, product_id: input.productId, asin: input.asin ?? null, sku: input.sku ?? null, source_ref: input.sourceRef ?? 'manual:onboarding', expected_revision: input.expectedRevision }) })); }

  async addOnboardingSource(context: OperationContext, input: { sourceRef: string; mode: 'provided' | 'observed' | 'imported' | 'assisted'; label?: string; scope?: string; status?: 'available' | 'unavailable'; expectedRevision: number }): Promise<OnboardingPayload> { return normalizeOnboarding(await this.request<unknown>('/onboarding/sources', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, source_ref: input.sourceRef, mode: input.mode, label: input.label ?? null, scope: input.scope ?? null, status: input.status ?? 'available', expected_revision: input.expectedRevision }) })); }

  async resolveOnboardingContradiction(context: OperationContext, input: { field: string; value: unknown; sourceType: string; sourceRef: string; expectedRevision: number }): Promise<OnboardingPayload> { return normalizeOnboarding(await this.request<unknown>('/onboarding/resolve', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, field: input.field, value: input.value, source_type: input.sourceType, source_ref: input.sourceRef, expected_revision: input.expectedRevision }) })); }

  async prepareOnboardingDiagnostic(context: OperationContext, input: { commandId: string; expectedRevision: number }): Promise<OnboardingPayload> { return normalizeOnboarding(await this.request<unknown>('/onboarding/prepare-diagnostic', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, command_id: input.commandId, expected_revision: input.expectedRevision }) })); }

  async recommendations(context: OperationContext, productId: string): Promise<ProductRecommendation[]> { const query = `?operation_id=${encodeURIComponent(context.id)}&account_id=${encodeURIComponent(context.accountId)}&marketplace_id=${encodeURIComponent(context.marketplaceId)}`; const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/recommendations${query}`)); return array(payload.recommendations).map((value) => { const item = record(value); return { area: stringValue(item.area, 'unknown'), status: stringValue(item.status, 'unknown'), rationale: array(item.rationale).map(String), blockers: array(item.blockers).map(String), requiredEvidence: array(item.required_evidence ?? item.requiredEvidence).map(String), evidenceRefs: array(item.evidence_refs ?? item.evidenceRefs).map(String), nextStep: stringValue(item.next_step ?? item.nextStep, 'Aguardando próxima avaliação'), sideEffects: array(item.side_effects ?? item.sideEffects).map(String) }; }); }

  async adsExposurePreview(context: OperationContext, input: { period: Record<string, unknown>; limit: string; observedSpend: string | null; pendingEstimates: Array<Record<string, unknown>>; reservations: Array<Record<string, unknown>>; safetyMargin: string; calculatedAt: string; policyRevision: string; observedSpendStatus: string; nativeLimitVerified: boolean; currentPolicyRevision: string; spendAgeSeconds: number | null; toleranceSeconds: number }): Promise<AdsExposurePreviewResult> { const payload = record(await this.request<unknown>('/ads/exposure/preview', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, period: input.period, limit: input.limit, observed_spend: input.observedSpend, pending_estimates: input.pendingEstimates, reservations: input.reservations, safety_margin: input.safetyMargin, calculated_at: input.calculatedAt, policy_revision: input.policyRevision, observed_spend_status: input.observedSpendStatus, native_limit_verified: input.nativeLimitVerified, current_policy_revision: input.currentPolicyRevision, spend_age_seconds: input.spendAgeSeconds, tolerance_seconds: input.toleranceSeconds }) })); return { snapshot: record(payload.snapshot), freshness: record(payload.freshness), source: stringValue(payload.source, 'unknown'), externalMutation: Boolean(payload.external_mutation), formula: stringValue(payload.formula) }; }

  async usage(context: OperationContext, options: { taskId?: string; period?: string; limit?: number } = {}): Promise<UsagePage> { const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId }); if (options.taskId) query.set('task_id', options.taskId); if (options.period) query.set('period', options.period); if (options.limit) query.set('limit', String(options.limit)); const payload = record(await this.request<unknown>(`/usage?${query.toString()}`)); const rawSummary = record(payload.summary); return { items: array(payload.items).map(normalizeUsage).filter((item): item is UsageItem => Boolean(item)), summary: { units: stringValue(rawSummary.units, '0'), totalCost: typeof rawSummary.total_cost === 'string' || typeof rawSummary.total_cost === 'number' ? String(rawSummary.total_cost) : null, currency: typeof rawSummary.currency === 'string' ? rawSummary.currency : null, costStatus: stringValue(rawSummary.cost_status, 'unknown'), costAvailable: Boolean(rawSummary.cost_available), missingCostCount: Number(rawSummary.missing_cost_count ?? 0), costDomain: stringValue(rawSummary.cost_domain, 'unknown'), adsExcluded: Boolean(rawSummary.ads_excluded) }, permissions: record(payload.permissions), externalMutation: Boolean(payload.external_mutation) }; }

  async previewReport(context: OperationContext, csvText: string, name: string): Promise<ReportPreviewResult> { const payload = record(await this.request<unknown>('/reports/preview', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, csv_text: csvText, name }) })); const period = record(payload.period); const periodText = typeof payload.period === 'string' ? payload.period : period.start || period.end ? `${stringValue(period.start, 'início não informado')} a ${stringValue(period.end, 'fim não informado')}` : null; return { status: stringValue(payload.status, 'unknown'), rowsCount: Number(payload.rows_count ?? 0), period: periodText, checksum: typeof payload.checksum === 'string' ? payload.checksum : null, duplicate: Boolean(payload.duplicate), previewRows: array(payload.preview_rows).map((row) => record(row)), warnings: array(payload.warnings).map(String) }; }

  async importReport(context: OperationContext, csvText: string, name: string, expectedChecksum?: string): Promise<ReportImportResult> { const payload = record(await this.request<unknown>('/reports/import', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, csv_text: csvText, name, expected_checksum: expectedChecksum }) })); const error = record(payload.error); const period = record(payload.period); const periodText = typeof payload.period === 'string' ? payload.period : period.start || period.end ? `${stringValue(period.start, 'início não informado')} a ${stringValue(period.end, 'fim não informado')}` : null; return { status: stringValue(payload.status, 'unknown'), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, rowsCount: Number(payload.rows_count ?? 0), acceptedCount: Number(payload.accepted_count ?? payload.rows_count ?? 0), duplicate: Boolean(payload.duplicate), checksum: typeof payload.checksum === 'string' ? payload.checksum : null, period: periodText, warnings: array(payload.warnings).map(String), errorLine: typeof error.line === 'number' ? error.line : typeof payload.error_line === 'number' ? payload.error_line : undefined, errorCode: typeof error.code === 'string' ? error.code : typeof payload.error_code === 'string' ? payload.error_code : undefined }; }

  async createProduct(context: OperationContext, input: { name: string; asin?: string; sku?: string; idempotencyKey?: string }): Promise<ProductRow> { const payload = record(await this.request<unknown>('/products', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, name: input.name, asin: input.asin, sku: input.sku, idempotency_key: input.idempotencyKey }) })); const product = normalizeProduct(payload.product ?? payload); if (!product) throw new ApiError('O serviço não retornou o produto criado.', 502, 'invalid_response'); return product; }
  async archiveProducts(context: OperationContext, products: ProductRow[], idempotencyKey = crypto.randomUUID()): Promise<{ status: string; archived: number; conflicts: number }> { const payload = record(await this.request<unknown>('/products/bulk-archive', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, items: products.map((product) => ({ product_id: product.id, expected_version: product.version ?? 1 })), idempotency_key: idempotencyKey }) })); return { status: stringValue(payload.status, 'unknown'), archived: array(payload.items).length, conflicts: array(payload.conflicts).length }; }

  async importAmazon(context: OperationContext, restart = false): Promise<AmazonImportResult> { const payload = record(await this.request<unknown>('/amazon/import', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, restart }) })); return { status: stringValue(payload.status, 'completed'), importedCount: Number(payload.imported_count ?? payload.importedCount ?? array(payload.products).length), hasMore: Boolean(payload.has_more), products: array(payload.products ?? payload.items).map(normalizeProduct).filter((item): item is ProductRow => Boolean(item)), message: typeof payload.message === 'string' ? payload.message : undefined }; }
  async previewAmazonImport(context: OperationContext, restart = false): Promise<AmazonImportPreviewResult> { const payload = record(await this.request<unknown>('/amazon/import/preview', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, restart }) })); return { status: stringValue(payload.status, 'preview'), itemsSeen: Number(payload.items_seen ?? 0), newCount: Number(payload.new_count ?? 0), updateCount: Number(payload.update_count ?? 0), conflictCount: Number(payload.conflict_count ?? 0), conflicts: array(payload.conflicts).map((entry) => { const item = record(entry); return { sku: stringValue(item.sku), existingAsin: stringValue(item.existing_asin), amazonAsin: stringValue(item.amazon_asin) }; }), hasMore: Boolean(payload.has_more), externalMutation: Boolean(payload.external_mutation) }; }

  async listingDraft(context: OperationContext, productId: string, attributes: Record<string, unknown> = {}): Promise<ListingDraft> { const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/listing-draft`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, product_id: productId, attributes, idempotency_key: crypto.randomUUID() }) })); const draft = record(payload.draft ?? payload); return { productId, title: stringValue(draft.title, 'Título não retornado'), bulletPoints: array(draft.bullet_points ?? draft.bulletPoints).map(String), description: stringValue(draft.description), backendSearchTerms: stringValue(draft.backend_search_terms ?? draft.backendSearchTerms), missingData: array(draft.missing_data ?? draft.missingData).map(String), reviewWarnings: array(draft.review_warnings ?? draft.reviewWarnings).map(String) }; }

  async productRequirements(context: OperationContext, productId: string): Promise<ProductRequirements> { const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/requirements${this.scope(context)}`)); return { status: stringValue(payload.status, 'unknown'), productId: stringValue(payload.product_id ?? productId, productId), productType: typeof payload.product_type === 'string' ? payload.product_type : null, requiredFields: array(payload.required_fields).map(String), missingFields: array(payload.missing_fields).map(String), schemaVersion: typeof payload.schema_version === 'string' ? payload.schema_version : null, evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, checkedAt: typeof payload.checked_at === 'string' ? payload.checked_at : null, validationScope: typeof payload.validation_scope === 'string' ? payload.validation_scope : null, warnings: array(payload.warnings).map(String) }; }

  async economics(context: OperationContext, productId: string): Promise<EconomicSnapshot> { const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/economics${this.scope(context)}`)); return normalizeEconomics(payload, context); }

  async estimateEconomics(context: OperationContext, productId: string, inputs: EconomicInputs): Promise<EconomicSnapshot> { const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/economics`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, inputs: { price: inputs.price, unit_cost: inputs.unitCost, fees: inputs.fees, shipping: inputs.shipping, taxes: inputs.taxes, packaging: inputs.packaging, currency: inputs.currency, observed_on: inputs.observedOn, unit: inputs.unit } }) })); return normalizeEconomics(payload, context); }

  async approveProposal(context: OperationContext, proposalId: string, revision: number, payloadHash: string): Promise<ProposalApprovalResult> { const payload = record(await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/approve`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, revision_id: String(revision), payload_hash: payloadHash }) })); return { status: stringValue(payload.status, 'unknown'), proposalId: stringValue(payload.id ?? payload.proposal_id, proposalId), revision: Number(payload.revision ?? revision) }; }

  async proposalEvidence(context: OperationContext, proposalId: string, revision: number): Promise<EvidenceRef[]> { const payload = record(await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/attachments${this.scope(context)}&revision_id=${encodeURIComponent(String(revision))}`)); return array(payload.items ?? payload.attachments ?? payload).map(normalizeEvidence).filter((item): item is EvidenceRef => Boolean(item)); }

  async attachProposalEvidence(context: OperationContext, proposalId: string, revision: number, evidenceIds: string[]): Promise<ProposalEvidenceAttachment> { const payload = record(await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/attachments`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, revision_id: revision, evidence_ids: evidenceIds }) })); return { proposalId: stringValue(payload.proposal_id ?? payload.proposalId, proposalId), revision: Number(payload.revision ?? revision), evidenceIds: array(payload.evidence_ids ?? payload.evidenceIds).map(String), attachedCount: Number(payload.attached_count ?? payload.attachedCount ?? array(payload.evidence_ids ?? payload.evidenceIds).length), externalMutation: Boolean(payload.external_mutation ?? payload.externalMutation) }; }

  async rejectProposal(context: OperationContext, proposalId: string, revision: number, payloadHash: string, reason: string, idempotencyKey?: string): Promise<ApprovalDecision> { return this.decideProposal(context, proposalId, revision, payloadHash, 'reject', reason, idempotencyKey); }

  async requestProposalChanges(context: OperationContext, proposalId: string, revision: number, payloadHash: string, reason: string, idempotencyKey?: string): Promise<ApprovalDecision> { return this.decideProposal(context, proposalId, revision, payloadHash, 'request-changes', reason, idempotencyKey); }

  private async decideProposal(context: OperationContext, proposalId: string, revision: number, payloadHash: string, action: 'reject' | 'request-changes', reason: string, idempotencyKey?: string): Promise<ApprovalDecision> { const payload = record(await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/${action}`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, revision_id: String(revision), payload_hash: payloadHash, reason, idempotency_key: idempotencyKey ?? crypto.randomUUID() }) })); const decision = normalizeApproval(payload); if (!decision) throw new ApiError('O serviço não retornou a decisão registrada.', 502, 'invalid_response'); return decision; }

  async proposalApprovals(context: OperationContext, proposalId: string): Promise<ApprovalDecision[]> { const payload = record(await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/approvals${this.scope(context)}`)); return array(payload.items ?? payload.approvals ?? payload).map(normalizeApproval).filter((item): item is ApprovalDecision => Boolean(item)); }

  async revokeProposal(context: OperationContext, proposalId: string, revision: number, reason: string, idempotencyKey?: string): Promise<ApprovalDecision> { const payload = record(await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/revoke`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, revision_id: String(revision), reason, idempotency_key: idempotencyKey ?? crypto.randomUUID() }) })); const decision = normalizeApproval(payload); if (!decision) throw new ApiError('O serviço não retornou a revogação registrada.', 502, 'invalid_response'); return decision; }

  async checkProposalDispatch(context: OperationContext, proposalId: string, revision: number, payloadValue: Record<string, unknown>): Promise<DispatchCheckResult> { const payload = record(await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/dispatch-check`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, revision_id: String(revision), payload: payloadValue }) })); return { status: stringValue(payload.status, 'unknown'), externalExecution: Boolean(payload.external_execution), approval: normalizeApproval(payload.approval) }; }

  async reportHistory(context: OperationContext): Promise<ReportHistoryItem[]> { const payload = record(await this.request<unknown>(`/reports/history${this.scope(context)}`)); return array(payload.items ?? payload.reports).map(normalizeReportHistory).filter((item): item is ReportHistoryItem => Boolean(item)); }

  async compareReports(context: OperationContext, input: { reportId: string; period: Record<string, unknown>; baseline: Record<string, unknown>; current: Record<string, unknown>; metricRef: string; confounders?: string[]; evidenceRefs?: string[] }): Promise<ReportComparisonResult> { return normalizeReportComparison(await this.request<unknown>('/reports/compare', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, report_id: input.reportId, period: input.period, baseline: input.baseline, current: input.current, metric_ref: input.metricRef, confounders: input.confounders ?? [], evidence_refs: input.evidenceRefs ?? [] }) })); }

  async auditPage(context: OperationContext, options: { limit?: number; cursor?: string; result?: string; objectType?: string; correlationId?: string } = {}): Promise<AuditPage> { const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId }); if (options.limit) query.set('limit', String(options.limit)); if (options.cursor) query.set('cursor', options.cursor); if (options.result) query.set('result', options.result); if (options.objectType) query.set('object_type', options.objectType); if (options.correlationId) query.set('correlation_id', options.correlationId); const payload = record(await this.request<unknown>(`/audit?${query.toString()}`)); return { items: array(payload.items).map(normalizeAudit).filter((item): item is AuditEvent => Boolean(item)), nextCursor: typeof payload.next_cursor === 'string' ? payload.next_cursor : null, coverage: stringValue(payload.coverage, 'unknown') }; }

  async auditStream(context: OperationContext, options: { limit?: number; result?: string; objectType?: string; correlationId?: string; intervalSeconds?: number; durationSeconds?: number } = {}, onPage?: (page: AuditPage) => void, signal?: AbortSignal): Promise<void> {
    const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId });
    if (options.limit) query.set('limit', String(options.limit));
    if (options.result) query.set('result', options.result);
    if (options.objectType) query.set('object_type', options.objectType);
    if (options.correlationId) query.set('correlation_id', options.correlationId);
    if (options.intervalSeconds) query.set('interval_seconds', String(options.intervalSeconds));
    if (options.durationSeconds) query.set('duration_seconds', String(options.durationSeconds));
    const headers = new Headers({ Accept: 'text/event-stream' });
    if (this.token) headers.set('Authorization', `Bearer ${this.token}`);
    let response: Response;
    try { response = await this.fetcher(`${this.baseUrl}/audit/stream?${query.toString()}`, { headers, signal }); }
    catch { throw new ApiError('Serviço indisponível. Nenhum dado foi alterado.', 0, 'offline'); }
    if (!response.ok) {
      let body: unknown = null;
      try { body = await response.json(); } catch { /* preserve the HTTP status */ }
      const item = record(body); const nested = record(item.error ?? item.detail);
      throw new ApiError(nestedMessage(item.message ?? item.detail ?? item.error, response.status === 401 ? 'Sessão não autorizada.' : 'A solicitação foi recusada.'), response.status, stringValue(nested.code ?? item.code, `http_${response.status}`));
    }
    if (!response.body) throw new ApiError('O servidor não retornou um fluxo de auditoria.', 502, 'invalid_response');
    const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = '';
    const consume = (block: string) => {
      const event = block.split(/\r?\n/).filter((line) => line.startsWith('event: '))[0]?.slice(7) ?? '';
      const data = block.split(/\r?\n/).filter((line) => line.startsWith('data: ')).map((line) => line.slice(6)).join('\n');
      if (event !== 'audit' || !data) return event === 'complete';
      const payload = record(JSON.parse(data));
      onPage?.({ items: array(payload.items).map(normalizeAudit).filter((item): item is AuditEvent => Boolean(item)), nextCursor: typeof payload.next_cursor === 'string' ? payload.next_cursor : null, coverage: stringValue(payload.coverage, 'unknown') });
      return false;
    };
    while (true) {
      const chunk = await reader.read();
      buffer += decoder.decode(chunk.value ?? new Uint8Array(), { stream: !chunk.done });
      const blocks = buffer.split(/\r?\n\r?\n/); buffer = blocks.pop() ?? '';
      if (blocks.some(consume) || chunk.done) break;
    }
  }

  async auditDetail(context: OperationContext, eventId: string): Promise<AuditEvent> { const payload = await this.request<unknown>(`/audit/${encodeURIComponent(eventId)}${this.scope(context)}`); const event = normalizeAudit(payload); if (!event) throw new ApiError('O serviço não retornou um evento de auditoria válido.', 502, 'invalid_response'); return event; }

  async executions(context: OperationContext, proposalId?: string): Promise<ApiExecution[]> { const query = this.scope(context) + (proposalId ? `&proposal_id=${encodeURIComponent(proposalId)}` : ''); const payload = record(await this.request<unknown>(`/executions${query}`)); return array(payload.items ?? payload.executions).map(normalizeExecution).filter((item): item is ApiExecution => Boolean(item)); }
  async inFlightExecutions(context: OperationContext, proposalId?: string): Promise<ApiExecution[]> { const query = this.scope(context) + (proposalId ? `&proposal_id=${encodeURIComponent(proposalId)}` : ''); const payload = record(await this.request<unknown>(`/executions/in-flight${query}`)); return array(payload.items).map(normalizeExecution).filter((item): item is ApiExecution => Boolean(item)); }

  async prepareExecution(context: OperationContext, proposalId: string, revision: number, payloadValue: Record<string, unknown>, idempotencyKey: string, mode: 'assisted' | 'simulated' = 'assisted'): Promise<ApiExecution> { const payload = await this.request<unknown>('/executions/prepare', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, proposal_id: proposalId, revision_id: String(revision), payload: payloadValue, idempotency_key: idempotencyKey, mode }) }); const execution = normalizeExecution(payload); if (!execution) throw new ApiError('O serviço não retornou a execução preparada.', 502, 'invalid_response'); return execution; }

  async sendExecution(context: OperationContext, executionId: string, expectedVersion: number, idempotencyKey: string): Promise<ApiExecution> { const payload = await this.request<unknown>(`/executions/${encodeURIComponent(executionId)}/send`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, expected_version: expectedVersion, idempotency_key: idempotencyKey }) }); const execution = normalizeExecution(payload); if (!execution) throw new ApiError('O serviço não retornou o envio assistido.', 502, 'invalid_response'); return execution; }

  async reconcileExecution(context: OperationContext, executionId: string, expectedVersion: number, outcome: 'confirmed' | 'partial' | 'unknown' | 'failed', externalReference?: string, verification: Record<string, unknown> = {}): Promise<ApiExecution> { const payload = await this.request<unknown>(`/executions/${encodeURIComponent(executionId)}/reconcile`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, expected_version: expectedVersion, outcome, external_reference: externalReference, verification }) }); const execution = normalizeExecution(payload); if (!execution) throw new ApiError('O serviço não retornou a reconciliação.', 502, 'invalid_response'); return execution; }
  async prepareCompensation(context: OperationContext, executionId: string, desiredAfter: Record<string, unknown>, idempotencyKey: string = crypto.randomUUID()): Promise<Record<string, unknown>> { return record(await this.request<unknown>(`/executions/${encodeURIComponent(executionId)}/compensation`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, desired_after: desiredAfter, idempotency_key: idempotencyKey }) })); }

  async transitionTask(context: OperationContext, taskId: string, status: string, expectedVersion: number, evidenceIds: string[] = []): Promise<ApiTask> { const payload = record(await this.request<unknown>(`/tasks/${encodeURIComponent(taskId)}/transition`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, status, expected_version: expectedVersion, evidence_ids: evidenceIds }) })); const task = normalizeTask(payload.task ?? payload); if (!task) throw new ApiError('O serviço não retornou a tarefa atualizada.', 502, 'invalid_response'); return task; }

  async verifyCase(context: OperationContext, caseId: string, result: 'passed' | 'failed', note: string, evidenceRefs: string[]): Promise<VerificationResult> { const payload = record(await this.request<unknown>(`/cases/${encodeURIComponent(caseId)}/verification`, { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, result, note, evidence_refs: evidenceRefs }) })); return { status: stringValue(payload.status, 'unknown'), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, result: stringValue(payload.result, result), verificationKind: stringValue(payload.verification_kind, 'human_review') }; }

  async diagnose(context: OperationContext, input: { productId: string; objective: string }, requestId: string = crypto.randomUUID()): Promise<DiagnosticResult> { const payload = record(await this.request<unknown>('/diagnostics/run', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, specialty: 'orchestrator', payload: { product_id: input.productId, objective: input.objective }, command_id: requestId }) })); return { status: stringValue(payload.status, 'unknown'), caseId: typeof payload.case_id === 'string' ? payload.case_id : undefined, facts: array(payload.facts ?? payload.findings).map((item) => typeof item === 'string' ? item : stringValue(record(item).text)), hypotheses: array(payload.hypotheses).map(String), missingData: array(payload.missing_data ?? payload.missingData).map(String), proposals: array(payload.proposals).map(normalizeProposal).filter((item): item is ProposalRevision => Boolean(item)), tasks: array(payload.tasks).map(normalizeTask).filter((item): item is ApiTask => Boolean(item)), evidenceIds: array(payload.evidence ?? payload.evidence_refs ?? payload.evidenceRefs).map((item) => typeof item === 'string' ? item : stringValue(record(item).id ?? record(item).evidence_id)).filter(Boolean), message: typeof payload.message === 'string' ? payload.message : undefined };
  }

  async conversation(context: OperationContext, text: string, requestId: string): Promise<ConversationResult> { const payload = record(await this.request<unknown>('/conversation', { method: 'POST', body: JSON.stringify({ context: { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id }, message: text, command_id: requestId }) })); return { status: stringValue(payload.status, 'unknown'), message: stringValue(payload.message ?? payload.answer, 'O serviço não retornou uma resposta.'), caseId: typeof payload.case_id === 'string' ? payload.case_id : undefined, taskId: typeof payload.task_id === 'string' ? payload.task_id : undefined, proposalId: typeof payload.proposal_id === 'string' ? payload.proposal_id : undefined, references: array(payload.references ?? payload.evidence).map(normalizeEvidence).filter((item): item is EvidenceRef => Boolean(item)), missingData: array(payload.missing_data).map(String), agentJobs: array(payload.agent_jobs).map((entry) => { const item = record(entry); return { id: stringValue(item.id), taskId: typeof item.task_id === 'string' ? item.task_id : null, specialty: stringValue(item.specialty, 'unknown'), status: stringValue(item.status, 'queued'), version: Number(item.version ?? 1) }; }).filter((item) => Boolean(item.id)) }; }

  private contextBody(context: OperationContext) {
    return { account_id: context.accountId, marketplace_id: context.marketplaceId, operation_id: context.id, currency: context.currency, timezone: context.timezone };
  }

  private scopeFull(context: OperationContext): string {
    return `${this.scope(context)}&currency=${encodeURIComponent(context.currency)}&timezone=${encodeURIComponent(context.timezone)}`;
  }

  async createCase(context: OperationContext, input: { report: string; hypothesis: string; productIds?: string[]; period?: { from: string; to: string }; evidenceIds?: string[]; idempotencyKey?: string }): Promise<ApiCase> {
    const payload = await this.request<unknown>('/cases', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), report: input.report, hypothesis: input.hypothesis, product_ids: input.productIds ?? [], period: input.period ?? null, evidence_ids: input.evidenceIds ?? [], idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) });
    const item = normalizeCase(payload);
    if (!item) throw new ApiError('O serviço não retornou o caso criado.', 502, 'invalid_response');
    return item;
  }

  async createTask(context: OperationContext, input: { caseId: string; title: string; assignee: string; criterion: string; priority?: number; dependsOn?: string[]; idempotencyKey?: string }): Promise<ApiTask> {
    const payload = await this.request<unknown>('/tasks', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), case_id: input.caseId, title: input.title, assignee: input.assignee, criterion: input.criterion, priority: input.priority ?? 0, depends_on: input.dependsOn ?? [], idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) });
    const task = normalizeTask(payload);
    if (!task) throw new ApiError('O serviço não retornou a tarefa criada.', 502, 'invalid_response');
    return task;
  }

  async prioritizeCaseTask(context: OperationContext, caseId: string, taskId: string, input: { expectedVersion: number; impact: number; urgency: number; confidence: number; cost: number; effort: number; criticality?: number }): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>(`/cases/${encodeURIComponent(caseId)}/tasks/${encodeURIComponent(taskId)}/prioritize`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: input.expectedVersion, impact: input.impact, urgency: input.urgency, confidence: input.confidence, cost: input.cost, effort: input.effort, criticality: input.criticality ?? 0 }) }));
  }

  async recordCaseRecurrence(context: OperationContext, caseId: string, input: { recurrenceKey: string; reason: string; evidenceRefs: string[]; expectedVersion: number }): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>(`/cases/${encodeURIComponent(caseId)}/recurrences`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), recurrence_key: input.recurrenceKey, reason: input.reason, evidence_refs: input.evidenceRefs, expected_version: input.expectedVersion }) }));
  }

  async reassignTask(context: OperationContext, taskId: string, assignee: string, expectedVersion: number): Promise<ApiTask> {
    const payload = await this.request<unknown>(`/tasks/${encodeURIComponent(taskId)}/reassign`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), assignee, expected_version: expectedVersion }) });
    const task = normalizeTask(payload);
    if (!task) throw new ApiError('O serviço não retornou a tarefa reatribuída.', 502, 'invalid_response');
    return task;
  }

  async reviseProposal(context: OperationContext, proposalId: string, expectedRevision: number, desired: Record<string, unknown>, idempotencyKey: string = crypto.randomUUID(), base?: Record<string, unknown>): Promise<ProposalRevision> {
    const payload = await this.request<unknown>(`/proposals/${encodeURIComponent(proposalId)}/revision`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_revision: expectedRevision, desired, ...(base ? { base } : {}), idempotency_key: idempotencyKey }) });
    const proposal = normalizeProposal(payload);
    if (!proposal) throw new ApiError('O serviço não retornou a nova revisão da proposta.', 502, 'invalid_response');
    return proposal;
  }

  async uploadEvidence(context: OperationContext, input: { filename: string; contentType: string; contentBase64: string; classification?: string; sourceRef?: string; caseId?: string; idempotencyKey?: string }): Promise<EvidenceUploadResult> {
    const payload = record(await this.request<unknown>('/evidences/upload', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), filename: input.filename, content_type: input.contentType, content_base64: input.contentBase64, classification: input.classification ?? 'document', source_ref: input.sourceRef ?? null, case_id: input.caseId ?? null, idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) }));
    return { id: stringValue(payload.id), filename: stringValue(payload.filename, input.filename), contentType: stringValue(payload.content_type, input.contentType), checksum: stringValue(payload.checksum), sizeBytes: Number(payload.size_bytes ?? 0), classification: stringValue(payload.classification, 'document'), status: stringValue(payload.status, 'active'), sourceType: stringValue(payload.source_type, 'operator:upload') };
  }

  async downloadEvidence(context: OperationContext, evidenceId: string): Promise<EvidenceDownloadResult> {
    const headers = new Headers();
    if (this.token) headers.set('Authorization', `Bearer ${this.token}`);
    const fetcher = this.fetcher;
    let response: Response;
    try { response = await fetcher(`${this.baseUrl}/evidences/${encodeURIComponent(evidenceId)}/download${this.scopeFull(context)}`, { method: 'GET', headers }); }
    catch { throw new ApiError('Serviço indisponível ao baixar evidência.', 0, 'offline'); }
    if (!response.ok) {
      let body: Json = {};
      try { body = record(await response.json()); } catch { body = {}; }
      const nested = record(body.error ?? body.detail);
      throw new ApiError(nestedMessage(body.message ?? body.detail ?? body.error, 'Não foi possível baixar a evidência.'), response.status, stringValue(nested.code ?? body.code, `http_${response.status}`));
    }
    const disposition = response.headers.get('Content-Disposition') ?? '';
    const match = /filename="?([^";]+)"?/i.exec(disposition);
    const filename = match ? match[1] : `${evidenceId}.bin`;
    const blob = await response.blob();
    return { blob, filename, contentType: response.headers.get('Content-Type') ?? 'application/octet-stream', checksum: response.headers.get('ETag') };
  }

  private normalizeKnowledgeRule(value: unknown): KnowledgeRule {
    const item = record(value);
    const rawScope = record(item.scope);
    const scope = Object.fromEntries(Object.entries(rawScope).map(([key, entry]) => [key, array(entry).map(String)]));
    return { id: stringValue(item.id), ruleRef: stringValue(item.rule_ref ?? item.ruleRef), revision: Number(item.revision ?? 1), supersedesId: typeof item.supersedes_id === 'string' ? item.supersedes_id : null, sourceRef: typeof item.source_ref === 'string' ? item.source_ref : null, sourceKind: stringValue(item.source_kind ?? item.sourceKind, 'inference'), consultedAt: typeof item.consulted_at === 'string' ? item.consulted_at : null, scope, status: stringValue(item.status, 'draft'), summary: stringValue(item.summary), supportRefs: array(item.support_refs).map(String), affectedDecisions: array(item.affected_decisions).map(String), reassessmentRequired: Boolean(item.reassessment_required), externalMutation: Boolean(item.external_mutation) };
  }

  async knowledgeRules(context: OperationContext, options: { ruleRef?: string; status?: string; latestOnly?: boolean } = {}): Promise<KnowledgeRule[]> {
    const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId, currency: context.currency, timezone: context.timezone, latest_only: String(options.latestOnly ?? true) });
    if (options.ruleRef) query.set('rule_ref', options.ruleRef);
    if (options.status) query.set('rule_status', options.status);
    const payload = record(await this.request<unknown>(`/rules?${query.toString()}`));
    return array(payload.items).map((entry) => this.normalizeKnowledgeRule(entry));
  }

  async createKnowledgeRule(context: OperationContext, input: { ruleRef: string; sourceRef?: string | null; sourceKind: 'official' | 'business' | 'inference'; consultedAt: string; scope?: Record<string, string[]>; status?: 'draft' | 'reviewed' | 'stale' | 'conflicting' | 'retired'; summary: string; supportRefs?: string[]; affectedDecisions?: string[]; idempotencyKey?: string }): Promise<KnowledgeRule> {
    const payload = await this.request<unknown>('/rules', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), rule_ref: input.ruleRef, source_ref: input.sourceRef ?? null, source_kind: input.sourceKind, consulted_at: input.consultedAt, scope: input.scope ?? {}, status: input.status ?? 'draft', summary: input.summary, support_refs: input.supportRefs ?? [], affected_decisions: input.affectedDecisions ?? [], idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) });
    return this.normalizeKnowledgeRule(payload);
  }

  async reviseKnowledgeRule(context: OperationContext, ruleId: string, input: { expectedRevision: number; sourceRef?: string | null; sourceKind: 'official' | 'business' | 'inference'; consultedAt: string; scope?: Record<string, string[]>; status: 'draft' | 'reviewed' | 'stale' | 'conflicting' | 'retired'; summary: string; supportRefs?: string[]; affectedDecisions?: string[]; idempotencyKey?: string }): Promise<KnowledgeRule> {
    const payload = await this.request<unknown>(`/rules/${encodeURIComponent(ruleId)}/revision`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_revision: input.expectedRevision, source_ref: input.sourceRef ?? null, source_kind: input.sourceKind, consulted_at: input.consultedAt, scope: input.scope ?? {}, status: input.status, summary: input.summary, support_refs: input.supportRefs ?? [], affected_decisions: input.affectedDecisions ?? [], idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) });
    return this.normalizeKnowledgeRule(payload);
  }

  async retireKnowledgeRule(context: OperationContext, ruleId: string, expectedRevision: number): Promise<KnowledgeRule> {
    const payload = await this.request<unknown>(`/rules/${encodeURIComponent(ruleId)}/retire`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_revision: expectedRevision }) });
    return this.normalizeKnowledgeRule(payload);
  }

  async integrationCapabilities(context: OperationContext): Promise<IntegrationCapabilitiesResult> {
    const payload = record(await this.request<unknown>(`/integrations/capabilities${this.scope(context)}`));
    return {
      items: array(payload.items).map((entry) => {
        const item = record(entry);
        return { id: stringValue(item.id), provider: stringValue(item.provider), objectType: stringValue(item.object_type), source: stringValue(item.source), readMode: stringValue(item.read_mode, 'unavailable'), writeMode: stringValue(item.write_mode, 'not_supported'), verificationMode: stringValue(item.verification_mode, 'unknown'), limitations: array(item.limitations).map(String), alternative: typeof item.alternative === 'string' ? item.alternative : null, configured: Boolean(item.configured) };
      }),
      coverage: stringValue(payload.coverage, 'unavailable'),
      externalMutation: Boolean(payload.external_mutation),
    };
  }

  async verifyIntegration(context: OperationContext, provider: 'amazon_sp_api' | 'amazon_sp_api_catalog' | 'amazon_sp_api_pricing' | 'amazon_sp_api_reports' | 'amazon_ads_api' = 'amazon_sp_api'): Promise<IntegrationVerificationResult> {
    const payload = record(await this.request<unknown>('/integrations/verify', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), provider }) }));
    return { status: stringValue(payload.status, 'unknown'), provider: stringValue(payload.provider, provider), errorCode: typeof payload.error_code === 'string' ? payload.error_code : undefined, httpStatus: typeof payload.http_status === 'number' ? payload.http_status : null, itemsSeen: Number(payload.items_seen ?? 0), sampleSkus: array(payload.sample_skus).map(String), observedAt: typeof payload.observed_at === 'string' ? payload.observed_at : undefined, evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, externalMutation: Boolean(payload.external_mutation) };
  }

  async qualifyPilot(context: OperationContext, input: { isolationVerified: boolean; accessDenialVerified: boolean; secretRedactionVerified: boolean; auditVerified: boolean; restoreVerified: boolean; externalActionsUnknown?: boolean; evidenceRefs: string[] }): Promise<PilotQualificationResult> {
    const payload = record(await this.request<unknown>('/pilot/qualify', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), isolation_verified: input.isolationVerified, access_denial_verified: input.accessDenialVerified, secret_redaction_verified: input.secretRedactionVerified, audit_verified: input.auditVerified, restore_verified: input.restoreVerified, external_actions_unknown: input.externalActionsUnknown ?? false, evidence_refs: input.evidenceRefs }) }));
    return { status: stringValue(payload.status, 'unknown'), qualified: Boolean(payload.qualified ?? payload.status === 'qualified'), blockers: array(payload.blockers).map(String), evidenceRefs: array(payload.evidence_refs).map(String), externalMutation: Boolean(payload.external_mutation), raw: payload };
  }

  private normalizePublication(value: unknown): PublicationAttempt | null {
    const item = record(value);
    const id = stringValue(item.id);
    if (!id) return null;
    return { id, proposalId: stringValue(item.proposal_id), revision: Number(item.revision ?? 1), payload: record(item.payload), payloadHash: stringValue(item.payload_hash), status: stringValue(item.status, 'unknown'), externalReference: typeof item.external_reference === 'string' ? item.external_reference : null, version: Number(item.version ?? 1), verification: record(item.verification), createdAt: typeof item.created_at === 'string' ? item.created_at : null, updatedAt: typeof item.updated_at === 'string' ? item.updated_at : null };
  }

  async publications(context: OperationContext, proposalId?: string): Promise<PublicationAttempt[]> {
    const query = this.scope(context) + (proposalId ? `&proposal_id=${encodeURIComponent(proposalId)}` : '');
    const payload = record(await this.request<unknown>(`/publications${query}`));
    return array(payload.items).map((entry) => this.normalizePublication(entry)).filter((item): item is PublicationAttempt => Boolean(item));
  }

  async preparePublication(context: OperationContext, proposalId: string, revision: number, payloadValue: Record<string, unknown>, idempotencyKey: string = crypto.randomUUID()): Promise<PublicationAttempt> {
    const payload = await this.request<unknown>('/publications/prepare', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), proposal_id: proposalId, revision_id: String(revision), payload: payloadValue, idempotency_key: idempotencyKey }) });
    const item = this.normalizePublication(payload);
    if (!item) throw new ApiError('O serviço não retornou a tentativa de publicação.', 502, 'invalid_response');
    return item;
  }

  async sendPublication(context: OperationContext, attemptId: string, expectedVersion: number, idempotencyKey: string = crypto.randomUUID(), options: { executeExternal?: boolean; authorizedReference?: string } = {}): Promise<PublicationAttempt> {
    const payload = await this.request<unknown>(`/publications/${encodeURIComponent(attemptId)}/send`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: expectedVersion, idempotency_key: idempotencyKey, execute_external: options.executeExternal ?? false, authorized_reference: options.authorizedReference?.trim() || null }) });
    const item = this.normalizePublication(payload);
    if (!item) throw new ApiError('O serviço não retornou o envio assistido de publicação.', 502, 'invalid_response');
    return item;
  }

  async reconcilePublication(context: OperationContext, attemptId: string, expectedVersion: number, outcome: 'confirmed' | 'partial' | 'unknown' | 'failed', externalReference?: string, verification: Record<string, unknown> = {}): Promise<PublicationAttempt> {
    const payload = await this.request<unknown>(`/publications/${encodeURIComponent(attemptId)}/reconcile`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: expectedVersion, outcome, external_reference: externalReference, verification }) });
    const item = this.normalizePublication(payload);
    if (!item) throw new ApiError('O serviço não retornou a reconciliação da publicação.', 502, 'invalid_response');
    return item;
  }

  async offerReadiness(context: OperationContext, productId: string, region: string): Promise<OfferReadinessResult> {
    const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/offer-readiness${this.scopeFull(context)}&region=${encodeURIComponent(region)}`));
    return { status: stringValue(payload.status, 'unknown'), productId, region, blockers: array(payload.blockers).map(String), requiredEvidence: array(payload.required_evidence).map(String), raw: payload };
  }

  async pricingScenarios(context: OperationContext, productId: string, input: { scenarios: Array<Record<string, unknown>>; evidenceRefs?: string[]; logisticsOptions?: Array<Record<string, unknown>>; personalizationRequired?: boolean; idempotencyKey?: string }): Promise<PricingScenariosResult> {
    const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/pricing-scenarios`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), scenarios: input.scenarios, evidence_refs: input.evidenceRefs ?? [], logistics_options: input.logisticsOptions ?? [], personalization_required: input.personalizationRequired ?? false, idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) }));
    return { status: stringValue(payload.status, 'unknown'), scenarios: array(payload.scenarios).map(record), warnings: array(payload.warnings).map(String), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, raw: payload };
  }

  async prepareCommercialChange(context: OperationContext, productId: string, input: { proposedPrice: string; effectiveFrom: string; effectiveUntil: string; verificationPlan: string[]; expectedEconomicVersion?: number | null; idempotencyKey?: string }): Promise<CommercialChangeResult> {
    const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/commercial-change`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), proposed_price: input.proposedPrice, effective_from: input.effectiveFrom, effective_until: input.effectiveUntil, verification_plan: input.verificationPlan, expected_economic_version: input.expectedEconomicVersion ?? null, idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) }));
    return { status: stringValue(payload.status, 'unknown'), proposedPrice: stringValue(payload.proposed_price, input.proposedPrice), warnings: array(payload.warnings).map(String), blockers: array(payload.blockers).map(String), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, raw: payload };
  }

  async customReadiness(context: OperationContext, productId: string, input: { personalizationNeed: boolean; regionalAvailability: 'available' | 'unavailable' | 'unknown'; productSuitability: 'suitable' | 'conditional' | 'unsuitable' | 'unknown'; eligibility: Record<string, unknown>; alternatives?: string[] }): Promise<CustomReadinessResult> {
    const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/custom/readiness`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), personalization_need: input.personalizationNeed, regional_availability: input.regionalAvailability, product_suitability: input.productSuitability, eligibility: input.eligibility, alternatives: input.alternatives ?? [] }) }));
    return { status: stringValue(payload.status, 'unknown'), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, blockers: array(payload.blockers).map(String), rationale: array(payload.rationale).map(String), alternatives: array(payload.alternatives).map(String), raw: payload };
  }

  async customReadinessHistory(context: OperationContext, productId: string, limit = 50, cursor = 0): Promise<Array<Record<string, unknown>>> {
    const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/custom/readiness/history${this.scopeFull(context)}&limit=${limit}&cursor=${cursor}`));
    return array(payload.items).map(record);
  }

  private normalizeCustomProposal(value: unknown, fallbackProductId: string): CustomProposal {
    const item = record(value);
    return { proposalId: stringValue(item.proposal_id ?? item.id), productId: stringValue(item.product_id, fallbackProductId), revision: Number(item.revision ?? 1), status: stringValue(item.status, 'unknown'), modelVersion: stringValue(item.model_version), ruleVersion: typeof item.rule_version === 'string' ? item.rule_version : null, evidenceId: typeof item.evidence_id === 'string' ? item.evidence_id : null, blockers: array(item.blockers).map(String), raw: item };
  }

  async createCustomProposal(context: OperationContext, productId: string, input: { proposalId: string; modelVersion: string; options: Array<Record<string, unknown>>; pricingRules?: Array<Record<string, unknown>>; productionHandoff: string; captured: Record<string, unknown>; production: Record<string, unknown>; costsValidated?: boolean; logisticsValidated?: boolean; costEvidenceRefs?: string[]; logisticsEvidenceRefs?: string[]; ruleVersion?: string | null; idempotencyKey?: string }): Promise<CustomProposal> {
    const payload = await this.request<unknown>(`/products/${encodeURIComponent(productId)}/custom/proposals`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), proposal_id: input.proposalId, model_version: input.modelVersion, options: input.options, pricing_rules: input.pricingRules ?? [], production_handoff: input.productionHandoff, captured: input.captured, production: input.production, costs_validated: input.costsValidated ?? false, logistics_validated: input.logisticsValidated ?? false, cost_evidence_refs: input.costEvidenceRefs ?? [], logistics_evidence_refs: input.logisticsEvidenceRefs ?? [], rule_version: input.ruleVersion ?? null, idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) });
    return this.normalizeCustomProposal(payload, productId);
  }

  async reviseCustomProposal(context: OperationContext, productId: string, proposalId: string, input: { expectedRevision: number; productionSpec?: Record<string, unknown> | null; ruleVersion?: string | null; idempotencyKey?: string }): Promise<CustomProposal> {
    const payload = await this.request<unknown>(`/products/${encodeURIComponent(productId)}/custom/proposals/${encodeURIComponent(proposalId)}/revision`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_revision: input.expectedRevision, production_spec: input.productionSpec ?? null, rule_version: input.ruleVersion ?? null, idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) });
    return this.normalizeCustomProposal(payload, productId);
  }

  async approveCustomProposal(context: OperationContext, productId: string, proposalId: string, expectedRevision: number, authorizationRef: string): Promise<CustomProposal> {
    const payload = await this.request<unknown>(`/products/${encodeURIComponent(productId)}/custom/proposals/${encodeURIComponent(proposalId)}/approve`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_revision: expectedRevision, authorization_ref: authorizationRef, idempotency_key: crypto.randomUUID() }) });
    return this.normalizeCustomProposal(payload, productId);
  }

  async checkCustomActivation(context: OperationContext, productId: string, proposalId: string, input: { authorizationRef: string; correlationId: string; currentModelVersion: string; currentRuleVersion?: string | null }): Promise<CustomProposal> {
    const payload = await this.request<unknown>(`/products/${encodeURIComponent(productId)}/custom/proposals/${encodeURIComponent(proposalId)}/activation-check`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), authorization_ref: input.authorizationRef, correlation_id: input.correlationId, current_model_version: input.currentModelVersion, current_rule_version: input.currentRuleVersion ?? null }) });
    return this.normalizeCustomProposal(payload, productId);
  }

  async customProposalHistory(context: OperationContext, productId: string, proposalId: string, limit = 50, cursor = 0): Promise<Array<Record<string, unknown>>> {
    const payload = record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/custom/proposals/${encodeURIComponent(proposalId)}/history${this.scopeFull(context)}&limit=${limit}&cursor=${cursor}`));
    return array(payload.items).map(record);
  }

  private normalizeBudgetEnvelope(value: unknown, fallbackRef: string): BudgetEnvelope {
    const item = record(value);
    return { envelopeRef: stringValue(item.envelope_ref ?? item.envelopeRef, fallbackRef), periodStart: stringValue(item.period_start), periodEnd: stringValue(item.period_end), currency: stringValue(item.currency, 'USD'), version: Number(item.version ?? 1), status: stringValue(item.status, 'unknown'), limitAmount: decimalText(item.limit_amount ?? item.limit), observedSpend: decimalText(item.observed_spend), reservedAmount: decimalText(item.reserved_amount), availableAmount: decimalText(item.available_amount), investmentReady: Boolean(item.investment_ready), monitoringStatus: typeof item.monitoring_status === 'string' ? item.monitoring_status : null, increaseBlocked: Boolean(item.increase_blocked), raw: item };
  }

  private normalizeBudgetReservation(value: unknown): BudgetReservation {
    const item = record(value);
    return { id: stringValue(item.id), envelopeRef: stringValue(item.envelope_ref), reservationRef: stringValue(item.reservation_ref), amount: stringValue(item.amount, '0'), currency: stringValue(item.currency, 'USD'), status: stringValue(item.status, 'unknown'), version: Number(item.version ?? 1), externalReference: typeof item.external_reference === 'string' ? item.external_reference : null };
  }

  async budgetEnvelope(context: OperationContext, envelopeRef: string, periodStart: string, periodEnd: string, currency = context.currency): Promise<BudgetEnvelope> {
    const payload = await this.request<unknown>(`/budgets/${encodeURIComponent(envelopeRef)}${this.scope(context)}&period_start=${encodeURIComponent(periodStart)}&period_end=${encodeURIComponent(periodEnd)}&currency=${encodeURIComponent(currency)}`);
    return this.normalizeBudgetEnvelope(payload, envelopeRef);
  }

  async setBudgetEconomicModel(context: OperationContext, envelopeRef: string, input: { periodStart: string; periodEnd: string; currency?: string; expectedVersion: number; modelRef: string; status: 'published' | 'estimated' | 'stale'; validUntil?: string | null; costsConsidered?: string[]; gaps?: string[]; sourceRefs?: string[] }): Promise<BudgetEnvelope> {
    const payload = await this.request<unknown>(`/budgets/${encodeURIComponent(envelopeRef)}/economic-model`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), period_start: input.periodStart, period_end: input.periodEnd, currency: input.currency ?? context.currency, expected_version: input.expectedVersion, model_ref: input.modelRef, status: input.status, valid_until: input.validUntil ?? null, costs_considered: input.costsConsidered ?? [], gaps: input.gaps ?? [], source_refs: input.sourceRefs ?? [] }) });
    return this.normalizeBudgetEnvelope(payload, envelopeRef);
  }

  async updateBudgetObservation(context: OperationContext, envelopeRef: string, input: { periodStart: string; periodEnd: string; currency?: string; expectedVersion: number; observedSpend: string | null; pendingEstimate?: string; observedSpendStatus: 'known' | 'estimated' | 'unknown'; observedSpendAt: string; spendToleranceSeconds: number; nativeLimitVerified?: boolean }): Promise<BudgetEnvelope> {
    const payload = await this.request<unknown>(`/budgets/${encodeURIComponent(envelopeRef)}/observation`, { method: 'PUT', body: JSON.stringify({ context: this.contextBody(context), period_start: input.periodStart, period_end: input.periodEnd, currency: input.currency ?? context.currency, expected_version: input.expectedVersion, observed_spend: input.observedSpend, pending_estimate: input.pendingEstimate ?? '0', observed_spend_status: input.observedSpendStatus, observed_spend_at: input.observedSpendAt, spend_tolerance_seconds: input.spendToleranceSeconds, native_limit_verified: input.nativeLimitVerified ?? false }) });
    return this.normalizeBudgetEnvelope(payload, envelopeRef);
  }

  async budgetReservations(context: OperationContext, envelopeRef: string, periodStart: string, periodEnd: string, currency = context.currency): Promise<BudgetReservation[]> {
    const payload = record(await this.request<unknown>(`/budgets/${encodeURIComponent(envelopeRef)}/reservations${this.scope(context)}&period_start=${encodeURIComponent(periodStart)}&period_end=${encodeURIComponent(periodEnd)}&currency=${encodeURIComponent(currency)}`));
    return array(payload.items).map((entry) => this.normalizeBudgetReservation(entry));
  }

  async reserveBudget(context: OperationContext, envelopeRef: string, input: { periodStart: string; periodEnd: string; currency?: string; amount: string; reservationRef: string; limitAmount: string; policyRevision: string; observedSpend?: string | null; pendingEstimate?: string; safetyMargin?: string; idempotencyKey?: string }): Promise<BudgetReservation> {
    const payload = await this.request<unknown>(`/budgets/${encodeURIComponent(envelopeRef)}/reservations`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), period_start: input.periodStart, period_end: input.periodEnd, currency: input.currency ?? context.currency, amount: input.amount, reservation_ref: input.reservationRef, idempotency_key: input.idempotencyKey ?? crypto.randomUUID(), limit_amount: input.limitAmount, policy_revision: input.policyRevision, observed_spend: input.observedSpend ?? null, pending_estimate: input.pendingEstimate ?? '0', safety_margin: input.safetyMargin ?? '0' }) });
    return this.normalizeBudgetReservation(payload);
  }

  async reconcileBudgetReservation(context: OperationContext, reservationId: string, expectedVersion: number, outcome: 'confirmed' | 'unknown' | 'failed' | 'released', externalReference?: string): Promise<BudgetReservation> {
    const payload = await this.request<unknown>(`/budgets/reservations/${encodeURIComponent(reservationId)}/reconcile`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: expectedVersion, outcome, external_reference: externalReference ?? null }) });
    return this.normalizeBudgetReservation(payload);
  }

  async prepareLimitedTest(context: OperationContext, input: { productId: string; testId: string; region: string; objective: string; targeting: Array<Record<string, unknown>>; budget: Record<string, unknown>; duration: string; stopRules: string[]; productEvidenceRefs?: string[]; idempotencyKey?: string }): Promise<LimitedTestResult> {
    const payload = record(await this.request<unknown>('/ads/limited-tests', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), product_id: input.productId, test_id: input.testId, region: input.region, objective: input.objective, targeting: input.targeting, budget: input.budget, duration: input.duration, stop_rules: input.stopRules, product_evidence_refs: input.productEvidenceRefs ?? [], idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) }));
    return { testId: stringValue(payload.test_id, input.testId), status: stringValue(payload.status, 'unknown'), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, warnings: array(payload.warnings).map(String), raw: payload };
  }

  async monitorLimitedTest(context: OperationContext, testId: string, input: { currency?: string; observedSpend?: string | null; observedAt?: string | null; limit: string; reserved: string; toleranceSeconds: number; policyRevision: string; currentPolicyRevision: string; increase: string; authorizationRef?: string | null; metrics?: Record<string, unknown>; budgetEnvelopeRef?: string | null; budgetPeriodStart?: string | null; budgetPeriodEnd?: string | null; budgetReservationRef?: string | null; idempotencyKey?: string }): Promise<LimitedTestResult> {
    const payload = record(await this.request<unknown>(`/ads/limited-tests/${encodeURIComponent(testId)}/monitor`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), test_id: testId, currency: input.currency ?? context.currency, observed_spend: input.observedSpend ?? null, observed_at: input.observedAt ?? null, limit: input.limit, reserved: input.reserved, tolerance_seconds: input.toleranceSeconds, policy_revision: input.policyRevision, current_policy_revision: input.currentPolicyRevision, increase: input.increase, authorization_ref: input.authorizationRef ?? null, metrics: input.metrics ?? {}, budget_envelope_ref: input.budgetEnvelopeRef ?? null, budget_period_start: input.budgetPeriodStart ?? null, budget_period_end: input.budgetPeriodEnd ?? null, budget_reservation_ref: input.budgetReservationRef ?? null, idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) }));
    return { testId, status: stringValue(record(payload.adjustment).status ?? payload.status, 'recorded'), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, warnings: array(payload.warnings).map(String), raw: payload };
  }

  async evaluateLimitedTest(context: OperationContext, testId: string, input: { version: string; design?: 'observational' | 'controlled' | 'native_if_available'; minimumSamples: number; sampleCount: number; evidenceRefs: string[]; baselineEvidenceRef?: string | null; costEvidenceRefs?: string[]; observedEffect?: 'positive' | 'negative' | 'neutral' | null; decisionRules: Array<Record<string, unknown>>; deviation?: boolean; idempotencyKey?: string }): Promise<LimitedTestResult> {
    const payload = record(await this.request<unknown>(`/ads/limited-tests/${encodeURIComponent(testId)}/evaluate`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), test_id: testId, version: input.version, design: input.design ?? 'observational', minimum_samples: input.minimumSamples, sample_count: input.sampleCount, evidence_refs: input.evidenceRefs, baseline_evidence_ref: input.baselineEvidenceRef ?? null, cost_evidence_refs: input.costEvidenceRefs ?? [], observed_effect: input.observedEffect ?? null, decision_rules: input.decisionRules, deviation: input.deviation ?? false, idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) }));
    return { testId, status: stringValue(payload.status, 'recorded'), evidenceId: typeof payload.evidence_id === 'string' ? payload.evidence_id : null, warnings: array(payload.warnings).map(String), raw: payload };
  }

  async limitedTestHistory(context: OperationContext, testId: string, limit = 50, cursor = 0): Promise<Array<Record<string, unknown>>> {
    const payload = record(await this.request<unknown>(`/ads/limited-tests/${encodeURIComponent(testId)}/history${this.scopeFull(context)}&limit=${limit}&cursor=${cursor}`));
    return array(payload.items).map(record);
  }

  async reportAdsExposure(context: OperationContext, input: { reportId: string; currency?: string; period: Record<string, unknown>; campaigns: Array<Record<string, unknown>> }): Promise<AdsExposureReportResult> {
    const payload = record(await this.request<unknown>('/ads/exposure/report', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), report_id: input.reportId, currency: input.currency ?? context.currency, period: input.period, campaigns: input.campaigns }) }));
    return { reportId: stringValue(payload.report_id, input.reportId), status: stringValue(payload.status, 'recorded'), coverage: stringValue(payload.coverage, 'unknown'), currency: stringValue(payload.currency, input.currency ?? context.currency), campaigns: array(payload.campaigns).map(record), raw: payload };
  }

  async adsExposureReportsHistory(context: OperationContext, limit = 50): Promise<Array<Record<string, unknown>>> {
    const payload = record(await this.request<unknown>(`/ads/exposure/reports/history${this.scopeFull(context)}&limit=${limit}`));
    return array(payload.items).map(record);
  }

  async adsExposureHistory(context: OperationContext, limit = 50): Promise<Array<Record<string, unknown>>> {
    const payload = record(await this.request<unknown>(`/ads/exposure/history${this.scopeFull(context)}&limit=${limit}`));
    return array(payload.items).map(record);
  }

  async notificationDeliveryHistory(context: OperationContext, notificationId: string, limit = 50): Promise<NotificationDeliveryEvent[]> {
    const payload = record(await this.request<unknown>(`/notifications/${encodeURIComponent(notificationId)}/delivery-history${this.scopeFull(context)}&limit=${limit}`));
    return array(payload.items).map((entry) => {
      const item = record(entry);
      return { id: stringValue(item.id ?? item.event_id), channel: stringValue(item.channel, 'internal'), status: stringValue(item.status ?? item.delivery_status, 'unknown'), providerStatus: typeof item.provider_status === 'string' ? item.provider_status : null, occurredAt: typeof item.occurred_at === 'string' ? item.occurred_at : typeof item.created_at === 'string' ? item.created_at : null, reason: typeof item.reason === 'string' ? item.reason : null, raw: item };
    });
  }

  private normalizeAgentJob(value: unknown): AgentJob {
    const item = record(value);
    return {
      id: stringValue(item.id),
      caseId: typeof item.case_id === 'string' ? item.case_id : null,
      taskId: typeof item.task_id === 'string' ? item.task_id : null,
      specialty: stringValue(item.specialty, 'unknown'),
      agentVersion: stringValue(item.agent_version, 'v1'),
      status: stringValue(item.status, 'queued'),
      steps: Number(item.steps ?? 0),
      costStatus: stringValue(item.cost_status, 'unknown'),
      usageEventId: typeof item.usage_event_id === 'string' ? item.usage_event_id : null,
      version: Number(item.version ?? 1),
      result: record(item.result),
      error: item.error ? record(item.error) : null,
      createdAt: typeof item.created_at === 'string' ? item.created_at : null,
      completedAt: typeof item.completed_at === 'string' ? item.completed_at : null,
    };
  }

  async agentJobs(context: OperationContext, options: { status?: string; caseId?: string } = {}): Promise<AgentJob[]> {
    const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId });
    if (options.status) query.set('status', options.status);
    if (options.caseId) query.set('case_id', options.caseId);
    const payload = record(await this.request<unknown>(`/agents/jobs?${query.toString()}`));
    return array(payload.items).map((entry) => this.normalizeAgentJob(entry));
  }

  async enqueueAgentJob(context: OperationContext, input: { specialty: string; payload?: Record<string, unknown>; caseId?: string; taskId?: string; agentVersion?: string; idempotencyKey?: string }): Promise<AgentJob> {
    const payload = await this.request<unknown>('/agents/jobs', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), specialty: input.specialty, payload: input.payload ?? {}, case_id: input.caseId ?? null, task_id: input.taskId ?? null, agent_version: input.agentVersion ?? 'v1', idempotency_key: input.idempotencyKey ?? crypto.randomUUID() }) });
    return this.normalizeAgentJob(payload);
  }

  async runAgentJob(context: OperationContext, jobId: string, expectedVersion: number): Promise<AgentJob> {
    const payload = await this.request<unknown>(`/agents/jobs/${encodeURIComponent(jobId)}/run`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: expectedVersion }) });
    return this.normalizeAgentJob(payload);
  }

  async cancelAgentJob(context: OperationContext, jobId: string, expectedVersion: number): Promise<AgentJob> {
    const payload = await this.request<unknown>(`/agents/jobs/${encodeURIComponent(jobId)}/cancel`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: expectedVersion }) });
    return this.normalizeAgentJob(payload);
  }

  private normalizeAccessGrant(value: unknown): AccessGrant {
    const item = record(value);
    return {
      id: stringValue(item.id),
      userId: stringValue(item.user_id),
      displayName: stringValue(item.display_name),
      role: stringValue(item.role),
      active: Boolean(item.active),
      permissionsVersion: Number(item.permissions_version ?? 1),
      createdBy: typeof item.created_by === 'string' ? item.created_by : null,
      revokedBy: typeof item.revoked_by === 'string' ? item.revoked_by : null,
      revokedAt: typeof item.revoked_at === 'string' ? item.revoked_at : null,
      version: Number(item.version ?? 1),
      issuedTokenOnce: typeof item.issued_token_once === 'string' ? item.issued_token_once : undefined,
    };
  }

  async accessGrants(context: OperationContext): Promise<AccessGrant[]> {
    const payload = record(await this.request<unknown>(`/access/grants${this.scope(context)}`));
    return array(payload.items).map((entry) => this.normalizeAccessGrant(entry));
  }

  async createAccessGrant(context: OperationContext, input: { userId: string; displayName: string; role: string; opaqueToken?: string }): Promise<AccessGrant> {
    const payload = await this.request<unknown>('/access/grants', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), user_id: input.userId, display_name: input.displayName, role: input.role, opaque_token: input.opaqueToken ?? null }) });
    return this.normalizeAccessGrant(payload);
  }

  async revokeAccessGrant(context: OperationContext, grantId: string, expectedVersion: number): Promise<AccessGrant> {
    const payload = await this.request<unknown>(`/access/grants/${encodeURIComponent(grantId)}/revoke`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: expectedVersion }) });
    return this.normalizeAccessGrant(payload);
  }

  private normalizeAutonomyRule(value: unknown): AutonomyRuleItem {
    const item = record(value);
    return {
      id: stringValue(item.id),
      ruleRef: stringValue(item.rule_ref),
      actionClass: stringValue(item.action_class),
      minAmount: stringValue(item.min_amount, '0'),
      maxAmount: stringValue(item.max_amount, '0'),
      currency: stringValue(item.currency, 'USD'),
      status: stringValue(item.status, 'active'),
      revision: Number(item.revision ?? 1),
      version: Number(item.version ?? 1),
    };
  }

  async autonomyRules(context: OperationContext): Promise<AutonomyRuleItem[]> {
    const payload = record(await this.request<unknown>(`/autonomy/rules${this.scope(context)}`));
    return array(payload.items).map((entry) => this.normalizeAutonomyRule(entry));
  }

  async configureAutonomyRule(context: OperationContext, input: { ruleRef: string; actionClass: string; minAmount: string; maxAmount: string; currency?: string }): Promise<AutonomyRuleItem> {
    const payload = await this.request<unknown>('/autonomy/rules', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), rule_ref: input.ruleRef, action_class: input.actionClass, min_amount: input.minAmount, max_amount: input.maxAmount, currency: input.currency ?? context.currency }) });
    return this.normalizeAutonomyRule(payload);
  }

  async simulateAutonomyRule(context: OperationContext, ruleRef: string, actionClass: string, amount: string): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>(`/autonomy/rules/${encodeURIComponent(ruleRef)}/simulate`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), action_class: actionClass, amount }) }));
  }

  async revokeAutonomyRule(context: OperationContext, ruleRef: string, expectedVersion: number): Promise<AutonomyRuleItem> {
    const payload = await this.request<unknown>(`/autonomy/rules/${encodeURIComponent(ruleRef)}/revoke`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), expected_version: expectedVersion }) });
    return this.normalizeAutonomyRule(payload);
  }

  async opsPosture(context: OperationContext): Promise<OpsPosture> {
    const payload = record(await this.request<unknown>(`/ops/posture${this.scope(context)}`));
    return {
      secretProvider: stringValue(payload.secret_provider, 'env'),
      databaseConfigured: Boolean(payload.database_configured),
      backupRestoreScriptReady: Boolean(payload.backup_restore_script_ready),
      opsRunbookReady: Boolean(payload.ops_runbook_ready),
      workerDaemonReady: Boolean(payload.worker_daemon_ready),
      workerHeartbeatExists: Boolean(payload.worker_heartbeat_exists),
      workerHeartbeatFresh: Boolean(payload.worker_heartbeat_fresh),
      agentLlmEnabled: Boolean(payload.agent_llm_enabled),
      llmCostPricingConfigured: Boolean(payload.llm_cost_pricing_configured),
      spApiWritePolicyEnabled: Boolean(payload.sp_api_write_policy_enabled),
      a11yManualChecklistReady: Boolean(payload.a11y_manual_checklist_ready),
      auditRedactionActive: Boolean(payload.audit_redaction_active),
      quarantineDownloadBlocked: Boolean(payload.quarantine_download_blocked),
      rlsIsolationEnforced: Boolean(payload.rls_isolation_enforced),
      pendingInfraItems: array(payload.pending_infra_items).map(String),
    };
  }

  async opsPreflight(context: OperationContext): Promise<DeploymentPreflight> {
    const payload = record(await this.request<unknown>(`/ops/preflight${this.scope(context)}`));
    const capabilities = Object.fromEntries(Object.entries(record(payload.capabilities)).map(([key, value]) => {
      const item = record(value);
      return [key, { status: stringValue(item.status, 'unknown'), enabled: item.enabled == null ? undefined : Boolean(item.enabled), read: item.read == null ? undefined : Boolean(item.read), missing: array(item.missing).map(String) }];
    }));
    return { status: stringValue(payload.status, 'unknown'), missingRead: array(payload.missing_read).map(String), missingAuthority: array(payload.missing_authority).map(String), writeEnabledByPolicy: Boolean(payload.write_enabled_by_policy), missingWrite: array(payload.missing_write).map(String), secretsExposed: Boolean(payload.secrets_exposed), nextActions: array(payload.next_actions).map(String), llmEnabledByPolicy: Boolean(payload.llm_enabled_by_policy), llmConfigured: Boolean(payload.llm_configured), llmCostPricingConfigured: Boolean(payload.llm_cost_pricing_configured), capabilities };
  }

  async opsIncidentsAndGates(context: OperationContext): Promise<{ incidents: OpsIncident[]; restoreGates: OpsRestoreGate[] }> {
    const payload = record(await this.request<unknown>(`/ops/incidents${this.scope(context)}`));
    return {
      incidents: array(payload.items).map((entry) => {
        const item = record(entry);
        return { id: stringValue(item.id), incidentId: stringValue(item.incident_id), severity: stringValue(item.severity, 'normal'), source: stringValue(item.source, 'unknown'), route: stringValue(item.route, 'operations'), status: stringValue(item.status, 'pending'), summary: stringValue(item.summary), escalationRequired: Boolean(item.escalation_required), missingData: array(item.missing_data).map(String) };
      }),
      restoreGates: array(payload.restore_gates).map((entry) => {
        const item = record(entry);
        return { id: stringValue(item.id), backupRef: stringValue(item.backup_ref), gateStatus: stringValue(item.gate_status, 'blocked'), auditPreserved: Boolean(item.audit_preserved), blockers: array(item.blockers).map(String) };
      }),
    };
  }

  async triageOpsIncident(context: OperationContext, input: { incidentId: string; observedAt: string; severity: 'critical' | 'high' | 'normal' | 'low'; source: 'application' | 'queue' | 'storage' | 'connector' | 'account' | 'unknown'; summary: string; evidenceRefs?: string[] }): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>('/ops/incidents/triage', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), incident_id: input.incidentId, observed_at: input.observedAt, severity: input.severity, source: input.source, summary: input.summary, evidence_refs: input.evidenceRefs ?? [] }) }));
  }

  async evaluateOpsRestoreGate(context: OperationContext, input: { backupRef: string; backupStatus: string; restoreStatus: string; externalStateKnown: boolean; auditPreserved: boolean }): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>('/ops/restore-gate', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), backup_ref: input.backupRef, backup_status: input.backupStatus, restore_status: input.restoreStatus, external_state_known: input.externalStateKnown, audit_preserved: input.auditPreserved }) }));
  }

  async sweepOpsRetention(context: OperationContext, dryRun = true): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>('/ops/retention/sweep', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), dry_run: dryRun }) }));
  }

  async assessAccountHealth(context: OperationContext, input: { observedAt: string; access: boolean; notices?: Array<Record<string, unknown>>; documents?: Record<string, string> }): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>('/account-health/assess', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), observed_at: input.observedAt, access: input.access, notices: input.notices ?? [], rules: [], documents: input.documents ?? {} }) }));
  }

  async assessProgramAndSupport(context: OperationContext, input: { assessmentId: string; program: string; need: string; availability: 'available' | 'unavailable' | 'unknown'; eligibility: 'confirmed' | 'pending' | 'not_eligible' | 'unknown'; evidenceRefs?: string[]; economicsRef?: string | null; supportRecipient?: string | null; supportChannel?: string | null; supportBody?: string | null }): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>('/programs/support/assess', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), assessment_id: input.assessmentId, program: input.program, need: input.need, availability: input.availability, eligibility: input.eligibility, evidence_refs: input.evidenceRefs ?? [], economics_ref: input.economicsRef ?? null, requirements: [], support_recipient: input.supportRecipient ?? null, support_channel: input.supportChannel ?? null, support_body: input.supportBody ?? null }) }));
  }

  async metricSeries(context: OperationContext, options: { metricName?: string; startDate?: string; endDate?: string } = {}): Promise<Array<Record<string, unknown>>> {
    const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId });
    if (options.metricName) query.set('metric_name', options.metricName);
    if (options.startDate) query.set('start_date', options.startDate);
    if (options.endDate) query.set('end_date', options.endDate);
    const payload = record(await this.request<unknown>(`/metrics/series?${query.toString()}`));
    return array(payload.items).map(record);
  }

  async orchestratorSessions(context: OperationContext): Promise<Array<Record<string, unknown>>> {
    const payload = record(await this.request<unknown>(`/orchestrator/sessions${this.scope(context)}`));
    return array(payload.items).map(record);
  }

  async listingVersions(context: OperationContext, options: { productId?: string; sku?: string } = {}): Promise<Array<Record<string, unknown>>> {
    const query = new URLSearchParams({ operation_id: context.id, account_id: context.accountId, marketplace_id: context.marketplaceId });
    if (options.productId) query.set('product_id', options.productId);
    if (options.sku) query.set('sku', options.sku);
    const payload = record(await this.request<unknown>(`/listing-versions?${query.toString()}`));
    return array(payload.items).map(record);
  }

  async productAssets(context: OperationContext, productId?: string): Promise<Array<Record<string, unknown>>> {
    const query = this.scope(context) + (productId ? `&product_id=${encodeURIComponent(productId)}` : '');
    const payload = record(await this.request<unknown>(`/assets${query}`));
    return array(payload.items).map(record);
  }

  async inspectProductCatalog(context: OperationContext, productId: string): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>(`/products/${encodeURIComponent(productId)}/inspect`, { method: 'POST', body: JSON.stringify({ context: this.contextBody(context) }) }));
  }

  async syncCatalogPricing(context: OperationContext, asin: string, options: { includeCatalog?: boolean; includePricing?: boolean } = {}): Promise<Record<string, unknown>> {
    return record(await this.request<unknown>('/catalog-pricing/sync', { method: 'POST', body: JSON.stringify({ context: this.contextBody(context), asin, include_catalog: options.includeCatalog ?? true, include_pricing: options.includePricing ?? true }) }));
  }

  async downloadExportRendered(context: OperationContext, exportId: string, format: 'json' | 'csv' | 'xlsx' | 'html' | 'pdf'): Promise<{ blob: Blob; filename: string }> {
    const headers = new Headers();
    if (this.token) headers.set('Authorization', `Bearer ${this.token}`);
    const query = `${this.scopeFull(context)}&format=${encodeURIComponent(format)}`;
    const response = await this.fetcher(`${this.baseUrl}/exports/${encodeURIComponent(exportId)}/download${query}`, { method: 'GET', headers, cache: 'no-store' });
    if (!response.ok) throw new ApiError(`Falha ao baixar exportação (${format}).`, response.status, 'export_download_failed');
    const blob = await response.blob();
    return { blob, filename: `team-amazon-export-${exportId}.${format}` };
  }
}

export const emptyOperationalData = (): OperationalData => ({ metrics: [], products: [], evidence: [], cases: [], tasks: [], proposals: [], generatedAt: null });
