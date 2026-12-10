"""FastAPI HTTP boundary for the Team Amazon assisted workflow.

Authentication is opaque bearer-token based and server-side only.  Authority
tokens are read from ``AUTHORITY_*`` environment variables and are never
returned in API responses or sent to the frontend.
"""

from __future__ import annotations

import os
import uuid
import secrets
import hashlib
import asyncio
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator, field_validator
from dotenv import load_dotenv
import psycopg
from .amazon_read import AmazonReadError, AmazonSettings
from .listing_ai import ListingAIError
from .recommendations import recommend_ads, recommend_custom
from .marketplace import marketplace_defaults, UnknownMarketplace
from .context import AccessContext, AuthorizationService, Principal
from .contracts import AuthorizationError, ConflictError, DomainError
from .report_import import ReportImportError
from .interview_ai import InterviewAIError
from .task_service import TaskService
from .economics import EconomicInputs
from .security import Redactor
from .exposure import ExposureError
from .ads_exposure_report import AdsExposureReportError
from .connectors import SecretVaultProvider, build_capabilities_matrix
from .components import merge_draft_values
from .preflight import assess_environment


def _token_matches(candidate: str, provided: str) -> bool:
    return bool(candidate) and len(provided) <= 4096 and secrets.compare_digest(candidate.encode('utf-8'), provided.encode('utf-8'))


def _safe_amazon_error_code(value: Any, fallback: str = 'amazon_request_failed') -> str:
    if (isinstance(value, str) and 0 < len(value) <= 100
            and all(char.isalnum() or char in '_:-' for char in value)):
        return value
    return fallback


def _idempotency_key_hash(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


from app.contracts import ContextScope

from .context import AccessContext, AuthorizationService, Principal
from .contracts import AuthorizationError, DomainError
from .api_service import WorkerPlatform, worker_platform


class ContextPayload(BaseModel):
    operation_id: str = Field(min_length=1)
    account_id: str = Field(min_length=1)
    marketplace_id: str = Field(min_length=1)
    currency: str = Field(default="USD", min_length=3, max_length=8)
    timezone: str = Field(default="UTC", min_length=1)


class ProductPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload | None = None
    operation_id: str | None = None
    account_id: str | None = None
    marketplace_id: str | None = None
    currency: str = "USD"
    timezone: str = "UTC"
    name: str = Field(min_length=1, max_length=500)
    asin: str | None = None
    sku: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    observed: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator('name')
    @classmethod
    def clean_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('name_required')
        return value.strip()

    @field_validator('asin', 'sku', mode='before')
    @classmethod
    def optional_identifier(cls, value: Any) -> Any:
        return value.strip() or None if isinstance(value, str) else value

    @model_validator(mode="after")
    def context_fields(self) -> "ProductPayload":
        if self.observed:
            raise ValueError('amazon_snapshot_server_only')
        if self.context is None and not all((self.operation_id, self.account_id, self.marketplace_id)):
            raise ValueError("context_required")
        return self

    def context_payload(self) -> ContextPayload:
        return self.context or ContextPayload(operation_id=self.operation_id, account_id=self.account_id,
                                              marketplace_id=self.marketplace_id, currency=self.currency, timezone=self.timezone)


class ProductPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = 1
    name: str | None = Field(default=None, min_length=1)


class ProductBulkItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: str = Field(min_length=1, max_length=100)
    expected_version: int = Field(default=1, ge=1)


class ProductBulkArchivePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    items: tuple[ProductBulkItem, ...] = Field(min_length=1, max_length=100)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class CasePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    report: str = Field(min_length=1)
    hypothesis: str = Field(min_length=1)
    product_ids: tuple[str, ...] = ()
    period: dict[str, str] | None = None
    evidence_ids: tuple[str, ...] = ()
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class CaseTransitionPayload(BaseModel):
    context: ContextPayload
    status: str
    evidence: bool = False
    expected_version: int = Field(default=1, ge=1)


class TaskPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    case_id: str
    title: str = Field(min_length=1)
    assignee: str = Field(min_length=1)
    criterion: str = Field(min_length=1)
    priority: int = 0
    depends_on: tuple[str, ...] = ()
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class TaskReassignPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    assignee: str = Field(min_length=1, max_length=120)
    expected_version: int = Field(ge=1)


class EvidenceUploadPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=3, max_length=120)
    content_base64: str = Field(min_length=1, max_length=800_000)
    classification: str = Field(default="document", min_length=1, max_length=80)
    source_ref: str | None = Field(default=None, max_length=200)
    case_id: str | None = Field(default=None, max_length=100)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class ProposalPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    case_id: str
    offer_id: str
    desired: dict[str, Any]


class ProposalRevisionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_revision: int = Field(ge=1)
    desired: dict[str, Any]
    base: dict[str, Any] | None = None
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class OnboardingAnswerPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    field: str = Field(min_length=1, max_length=100)
    value: Any = None
    source_type: Literal["provided", "observed", "imported", "assisted"] = "provided"
    source_ref: str = Field(default="operator_ui", min_length=1, max_length=200)
    expected_revision: int = Field(ge=1)


class OnboardingProductPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    product_id: str = Field(min_length=1, max_length=200)
    asin: str | None = None
    sku: str | None = None
    source_ref: str = Field(default="manual:onboarding", min_length=1, max_length=200)
    expected_revision: int = Field(ge=1)


class OnboardingSourcePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    source_ref: str = Field(min_length=1, max_length=200)
    mode: Literal["provided", "observed", "imported", "assisted"]
    label: str | None = Field(default=None, max_length=200)
    scope: str | None = Field(default=None, max_length=200)
    status: Literal["available", "unavailable"] = "available"
    expected_revision: int = Field(ge=1)


class OnboardingResolvePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    field: str = Field(min_length=1, max_length=100)
    value: Any = None
    source_type: Literal["provided", "observed", "imported", "assisted"]
    source_ref: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=1)


class OnboardingPreparePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    command_id: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=1)


class KnowledgeRulePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    rule_ref: str = Field(min_length=1, max_length=200)
    source_ref: str | None = Field(default=None, max_length=1000)
    source_kind: Literal["official", "business", "inference"] = "inference"
    consulted_at: datetime
    scope: dict[str, list[str]] = Field(default_factory=dict)
    status: Literal["draft", "reviewed", "stale", "conflicting", "retired"] = "draft"
    summary: str = Field(min_length=1, max_length=10000)
    support_refs: list[str] = Field(default_factory=list, max_length=100)
    affected_decisions: list[str] = Field(default_factory=list, max_length=100)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class KnowledgeRuleRevisionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_revision: int = Field(ge=1)
    source_ref: str | None = Field(default=None, max_length=1000)
    source_kind: Literal["official", "business", "inference"] = "inference"
    consulted_at: datetime
    scope: dict[str, list[str]] = Field(default_factory=dict)
    status: Literal["draft", "reviewed", "stale", "conflicting", "retired"] = "draft"
    summary: str = Field(min_length=1, max_length=10000)
    support_refs: list[str] = Field(default_factory=list, max_length=100)
    affected_decisions: list[str] = Field(default_factory=list, max_length=100)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class KnowledgeRuleRetirePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_revision: int = Field(ge=1)


class ProposalEvidencePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    revision_id: int = Field(ge=1)
    evidence_ids: list[str] = Field(min_length=1, max_length=100)


class ProposalApprovalPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    revision_id: str
    payload_hash: str = Field(min_length=64, max_length=64, pattern='^[0-9a-f]{64}$')
    reason: str | None = Field(default=None, max_length=2000)
    idempotency_key: str | None = Field(default=None, max_length=200)


class ProposalDecisionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    revision_id: str
    payload_hash: str = Field(min_length=64, max_length=64, pattern='^[0-9a-f]{64}$')
    reason: str = Field(min_length=10, max_length=2000)
    idempotency_key: str | None = Field(default=None, max_length=200)


class ProposalRevocationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    revision_id: str
    reason: str = Field(min_length=10, max_length=2000)
    idempotency_key: str | None = Field(default=None, max_length=200)


class ProposalDispatchCheckPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    revision_id: str
    payload: dict[str, Any]


class ExecutionPreparePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    proposal_id: str
    revision_id: str
    payload: dict[str, Any]
    idempotency_key: str = Field(min_length=1, max_length=200)
    mode: Literal['assisted', 'simulated', 'autonomous'] = 'assisted'
    autonomy_rule_id: str | None = Field(default=None, max_length=120)


class ExecutionSendPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)
    idempotency_key: str = Field(min_length=1, max_length=200)


class ExecutionReconcilePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)
    outcome: Literal['confirmed', 'partial', 'unknown', 'failed']
    external_reference: str | None = Field(default=None, max_length=500)
    verification: dict[str, Any] = Field(default_factory=dict)


class ExecutionCompensationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    desired_after: dict[str, Any]
    idempotency_key: str = Field(min_length=1, max_length=200)


class PublicationPreparePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    proposal_id: str
    revision_id: str
    payload: dict[str, Any]
    idempotency_key: str = Field(min_length=1, max_length=200)


class PublicationSendPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)
    idempotency_key: str = Field(min_length=1, max_length=200)
    execute_external: StrictBool = False
    authorized_reference: str | None = Field(default=None, max_length=300)


class PublicationReconcilePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)
    outcome: Literal['confirmed', 'partial', 'unknown', 'failed']
    external_reference: str | None = Field(default=None, max_length=500)
    verification: dict[str, Any] = Field(default_factory=dict)


class PauseRequestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    reason: str = Field(min_length=5, max_length=2000)


class PauseVersionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)


class ExecutionExportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    ttl_seconds: int = Field(default=900, ge=30, le=3600)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class ReportExportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    report: dict[str, Any]
    ttl_seconds: int = Field(default=900, ge=30, le=3600)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class NotificationCreatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    event_id: str = Field(min_length=1, max_length=200)
    event_type: str = Field(min_length=1, max_length=200)
    severity: Literal['info', 'notice', 'warning', 'critical'] = 'notice'
    title: str = Field(min_length=1, max_length=500)
    object_ref: str = Field(min_length=1, max_length=500)
    occurred_at: str = Field(min_length=1, max_length=80)
    recipient_id: str | None = Field(default=None, min_length=1, max_length=200)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    group_key: str | None = Field(default=None, max_length=300)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class NotificationPreferencesPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    channels: dict[str, bool] = Field(default_factory=lambda: {"internal": True})
    frequency: Literal['immediate', 'digest', 'off'] = 'immediate'
    quiet_hours: dict[str, Any] = Field(default_factory=dict)
    expected_version: int | None = Field(default=None, ge=0)


class NotificationReadPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int | None = Field(default=None, ge=1)


class NotificationDeliveryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    channel: Literal['internal', 'email', 'sms', 'webhook'] = 'internal'


class NotificationDeliveryReconcilePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    provider_status: Literal['accepted', 'delivered', 'failed', 'suppressed', 'expired', 'unknown', 'timeout'] | None = None
    expected_version: int | None = Field(default=None, ge=1)


class AdsExposurePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    period: dict[str, Any]
    limit: Decimal
    observed_spend: Decimal | None = None
    pending_estimates: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    reservations: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    safety_margin: Decimal = Decimal("0")
    calculated_at: str = Field(min_length=1, max_length=80)
    policy_revision: str = Field(min_length=1, max_length=200)
    observed_spend_status: Literal['known', 'estimated', 'unknown'] = 'known'
    native_limit_verified: bool = False
    current_policy_revision: str | None = None
    spend_age_seconds: int | None = Field(default=None, ge=0)
    tolerance_seconds: int = Field(default=3600, ge=0, le=31_536_000)
    budget_envelope_ref: str | None = Field(default=None, min_length=1, max_length=200)
    budget_period_start: str | None = Field(default=None, pattern=r'^\d{4}-\d{2}-\d{2}$')
    budget_period_end: str | None = Field(default=None, pattern=r'^\d{4}-\d{2}-\d{2}$')


class AdsExposureReportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    report_id: str = Field(min_length=1, max_length=200)
    currency: str = Field(min_length=3, max_length=3)
    period: dict[str, Any]
    campaigns: list[dict[str, Any]] = Field(min_length=1, max_length=500)


class LimitedTestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    product_id: str = Field(min_length=1, max_length=200)
    test_id: str = Field(min_length=1, max_length=200)
    region: str = Field(min_length=1, max_length=100)
    objective: str = Field(min_length=1, max_length=1000)
    targeting: list[dict[str, Any]] = Field(min_length=1, max_length=20)
    budget: dict[str, Any]
    duration: str = Field(min_length=1, max_length=100)
    stop_rules: list[str] = Field(min_length=1, max_length=20)
    product_evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class AdsMonitoringPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    test_id: str = Field(min_length=1, max_length=200)
    currency: str = Field(min_length=3, max_length=3)
    observed_spend: Decimal | None = Field(default=None, ge=0)
    observed_at: str | None = Field(default=None, max_length=80)
    limit: Decimal = Field(ge=0)
    reserved: Decimal = Field(ge=0)
    tolerance_seconds: int = Field(ge=0, le=31_536_000)
    policy_revision: str = Field(min_length=1, max_length=200)
    current_policy_revision: str = Field(min_length=1, max_length=200)
    increase: Decimal = Field(ge=0)
    authorization_ref: str | None = Field(default=None, max_length=300)
    metrics: dict[str, Any] = Field(default_factory=dict)
    budget_envelope_ref: str | None = Field(default=None, min_length=1, max_length=200)
    budget_period_start: str | None = Field(default=None, pattern=r'^\d{4}-\d{2}-\d{2}$')
    budget_period_end: str | None = Field(default=None, pattern=r'^\d{4}-\d{2}-\d{2}$')
    budget_reservation_ref: str | None = Field(default=None, min_length=1, max_length=200)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class AdsBudgetUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    campaign_id: str = Field(min_length=1, max_length=120)
    current_budget: Decimal = Field(gt=0)
    daily_budget: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    observed_spend: Decimal | None = Field(default=None, ge=0)
    observed_at: str | None = Field(default=None, max_length=80)
    limit: Decimal = Field(ge=0)
    reserved: Decimal = Field(ge=0)
    tolerance_seconds: int = Field(ge=0, le=31_536_000)
    policy_revision: str = Field(min_length=1, max_length=200)
    current_policy_revision: str = Field(min_length=1, max_length=200)
    authorization_ref: str = Field(min_length=1, max_length=300)
    native_limit_verified: bool = False
    execute_external: StrictBool = False
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class LimitedTestEvaluationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    test_id: str = Field(min_length=1, max_length=200)
    version: str = Field(min_length=1, max_length=50)
    design: Literal['observational', 'controlled', 'native_if_available'] = 'observational'
    minimum_samples: int = Field(ge=1, le=1_000_000)
    sample_count: int = Field(ge=0, le=1_000_000)
    evidence_refs: list[str] = Field(min_length=1, max_length=100)
    baseline_evidence_ref: str | None = Field(default=None, min_length=1, max_length=200)
    cost_evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    observed_effect: Literal['positive', 'negative', 'neutral'] | None = None
    decision_rules: list[dict[str, Any]] = Field(min_length=1, max_length=20)
    deviation: bool = False
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class CustomReadinessPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    personalization_need: bool
    regional_availability: Literal['available', 'unavailable', 'unknown'] = 'unknown'
    product_suitability: Literal['suitable', 'conditional', 'unsuitable', 'unknown'] = 'unknown'
    eligibility: dict[str, Any]
    alternatives: list[str] = Field(default_factory=list, max_length=20)


class CustomProposalPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    proposal_id: str = Field(min_length=1, max_length=200)
    model_version: str = Field(min_length=1, max_length=200)
    options: list[dict[str, Any]] = Field(min_length=1, max_length=100)
    pricing_rules: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    production_handoff: str = Field(min_length=1, max_length=500)
    captured: dict[str, Any]
    production: dict[str, Any]
    costs_validated: bool = False
    logistics_validated: bool = False
    cost_evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    logistics_evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    rule_version: str | None = Field(default=None, max_length=200)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class CustomProposalApprovalPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_revision: int = Field(ge=1)
    authorization_ref: str = Field(min_length=1, max_length=300)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class CustomProposalRevisionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_revision: int = Field(ge=1)
    production_spec: dict[str, Any] | None = None
    rule_version: str | None = Field(default=None, max_length=200)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class CustomActivationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    authorization_ref: str = Field(min_length=1, max_length=300)
    correlation_id: str = Field(min_length=1, max_length=300)
    current_model_version: str = Field(min_length=1, max_length=200)
    current_rule_version: str | None = Field(default=None, max_length=200)


class BudgetReservationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    period_start: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    period_end: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    currency: str = Field(min_length=3, max_length=3)
    amount: Decimal
    reservation_ref: str = Field(min_length=1, max_length=300)
    idempotency_key: str = Field(min_length=1, max_length=200)
    limit_amount: Decimal
    policy_revision: str = Field(min_length=1, max_length=200)
    observed_spend: Decimal | None = None
    pending_estimate: Decimal = Decimal("0")
    safety_margin: Decimal = Decimal("0")


class BudgetReconcilePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)
    outcome: Literal['confirmed', 'unknown', 'failed', 'released']
    external_reference: str | None = Field(default=None, max_length=500)


class BudgetEconomicModelPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    period_start: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    period_end: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    currency: str = Field(min_length=3, max_length=3)
    expected_version: int = Field(ge=1)
    model_ref: str = Field(min_length=1, max_length=300)
    status: Literal['published', 'estimated', 'stale']
    valid_until: str | None = Field(default=None, pattern=r'^\d{4}-\d{2}-\d{2}$')
    costs_considered: list[str] = Field(default_factory=list, max_length=100)
    gaps: list[str] = Field(default_factory=list, max_length=100)
    source_refs: list[str] = Field(default_factory=list, max_length=100)


class BudgetObservationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    period_start: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    period_end: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    currency: str = Field(min_length=3, max_length=3)
    expected_version: int = Field(ge=1)
    observed_spend: Decimal | None = None
    pending_estimate: Decimal = Decimal("0")
    observed_spend_status: Literal['known', 'estimated', 'unknown']
    observed_spend_at: datetime
    spend_tolerance_seconds: int = Field(ge=0, le=31_536_000)
    native_limit_verified: bool = False


class UsagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    task_id: str = Field(min_length=1, max_length=300)
    agent_id: str = Field(min_length=1, max_length=300)
    units: Decimal = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    cost: Decimal | None = Field(default=None, ge=0)
    cost_status: Literal['known', 'estimated', 'unknown'] = 'unknown'
    period: str = Field(min_length=1, max_length=100)
    metadata: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class DiagnosticPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    specialty: str = Field(min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)
    command_id: str | None = Field(default=None, max_length=200)


class ConversationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    command_id: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=8000)
    memory: list[dict[str, Any]] = Field(default_factory=list)


class ReportPayload(BaseModel):
    context: ContextPayload
    csv_text: str = Field(min_length=1, max_length=5_000_000)
    name: str = Field(default='Relatório operacional importado', min_length=1, max_length=200)
    expected_checksum: str | None = Field(default=None, min_length=64, max_length=64)


class ReportComparisonPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    report_id: str = Field(min_length=1, max_length=200)
    period: dict[str, Any]
    baseline: dict[str, Any]
    current: dict[str, Any]
    metric_ref: str = Field(min_length=1, max_length=200)
    confounders: list[str] = Field(default_factory=list, max_length=100)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)


class PilotQualificationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    isolation_verified: bool
    access_denial_verified: bool
    secret_redaction_verified: bool
    audit_verified: bool
    restore_verified: bool
    external_actions_unknown: bool = False
    evidence_refs: list[str] = Field(min_length=1, max_length=100)


class TaskTransitionPayload(BaseModel):
    context: ContextPayload
    status: str
    expected_version: int = Field(ge=1)
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)


class VerificationPayload(BaseModel):
    context: ContextPayload
    result: Literal['passed', 'failed']
    note: str = Field(min_length=10, max_length=4000)
    evidence_refs: list[str] = Field(min_length=1, max_length=100)


class AmazonImportPayload(BaseModel):
    context: ContextPayload
    restart: StrictBool = False


class ListingDraftPayload(BaseModel):
    context: ContextPayload
    product_id: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict, max_length=100)
    idempotency_key: str | None = Field(default=None, max_length=200)


class EconomicsPayload(BaseModel):
    context: ContextPayload
    inputs: EconomicInputs


class CommercialChangePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    proposed_price: Decimal = Field(ge=0)
    effective_from: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    effective_until: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    verification_plan: list[str] = Field(min_length=1, max_length=20)
    expected_economic_version: int | None = Field(default=None, ge=1)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class PricingScenariosPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    scenarios: list[dict[str, Any]] = Field(min_length=2, max_length=20)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    logistics_options: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    personalization_required: bool = False
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class AgentJobPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    specialty: str = Field(min_length=1, max_length=60)
    payload: dict[str, Any] = Field(default_factory=dict)
    case_id: str | None = None
    task_id: str | None = None
    agent_version: str = Field(default="v1", min_length=1, max_length=32)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=200)


class AgentJobVersionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)


class AccessGrantPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    user_id: str = Field(min_length=1, max_length=120)
    display_name: str = Field(min_length=1, max_length=200)
    role: Literal["reader", "viewer", "operator", "reviewer", "publisher", "approver", "admin"]
    opaque_token: str | None = Field(default=None, min_length=8, max_length=256)


class AccessGrantRevokePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)


class AutonomyRulePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    rule_ref: str = Field(min_length=1, max_length=160)
    action_class: str = Field(min_length=1, max_length=120)
    min_amount: Decimal = Field(default=Decimal("0"), ge=0)
    max_amount: Decimal = Field(default=Decimal("0"), ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class AutonomyRuleSimulatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    action_class: str = Field(min_length=1, max_length=120)
    amount: Decimal = Field(ge=0)


class AutonomyRuleRevokePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)


class IncidentTriagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    incident_id: str = Field(min_length=1, max_length=120)
    observed_at: str = Field(min_length=1, max_length=80)
    severity: Literal["critical", "high", "normal", "low"] = "normal"
    source: Literal["application", "queue", "storage", "connector", "account", "unknown"] = "unknown"
    summary: str = Field(min_length=1, max_length=2000)
    evidence_refs: list[str] = Field(default_factory=list, max_length=50)
    next_action: str | None = Field(default=None, max_length=200)


class RestoreGatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    backup_ref: str = Field(min_length=1, max_length=200)
    backup_status: str = Field(min_length=1, max_length=60)
    restore_status: str = Field(min_length=1, max_length=60)
    external_state_known: StrictBool = False
    audit_preserved: StrictBool = True


class RetentionSweepPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    dry_run: StrictBool = True


class AccountHealthPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    observed_at: str = Field(min_length=1, max_length=80)
    access: StrictBool = False
    notices: list[dict[str, Any]] | None = None
    rules: list[dict[str, Any]] = Field(default_factory=list)
    documents: dict[str, str] = Field(default_factory=dict)


class ProgramSupportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    assessment_id: str = Field(min_length=1, max_length=120)
    program: str = Field(min_length=1, max_length=120)
    need: str = Field(min_length=1, max_length=300)
    availability: Literal["available", "unavailable", "unknown"] = "unknown"
    eligibility: Literal["confirmed", "pending", "not_eligible", "unknown"] = "unknown"
    evidence_refs: list[str] = Field(default_factory=list, max_length=50)
    economics_ref: str | None = Field(default=None, max_length=200)
    requirements: list[str] = Field(default_factory=list, max_length=50)
    support_recipient: str | None = Field(default=None, max_length=200)
    support_channel: str | None = Field(default=None, max_length=80)
    support_body: str | None = Field(default=None, max_length=4000)


class AutonomousExecutePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    proposal_id: str
    revision_id: str
    payload: dict[str, Any]
    rule_ref: str = Field(min_length=1, max_length=120)
    action_class: str = Field(min_length=1, max_length=80)
    amount: str = Field(min_length=1, max_length=40)
    idempotency_key: str = Field(min_length=1, max_length=200)


class ProductInspectPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected: dict[str, Any] = Field(default_factory=dict)
    links: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    fields: list[dict[str, Any]] = Field(default_factory=list, max_length=50)
    assets: list[dict[str, Any]] = Field(default_factory=list, max_length=50)
    variation_family: dict[str, Any] | None = None
    refresh_external: StrictBool = False


class ListingDiffPreviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    product_id: str
    proposed_payload: dict[str, Any]
    expected_base_version: str = Field(min_length=1, max_length=60)
    proposal_id: str | None = None


class DiagnosticReviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    action: Literal["prepare", "resolve_hypothesis", "resolve_contradiction"] = "prepare"
    objective: str = Field(default="", max_length=1000)
    hypothesis_id: str | None = None
    statement: str | None = Field(default=None, max_length=1000)
    classification: str | None = None
    explanation: str | None = Field(default=None, max_length=1000)
    field: str | None = None
    selected_fact_id: str | None = None
    rationale: str | None = Field(default=None, max_length=1000)
    evidence_refs: list[str] = Field(default_factory=list, max_length=50)


class CaseTransitionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    target_status: str = Field(min_length=1, max_length=60)
    expected_version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=1000)
    resolution_summary: str | None = Field(default=None, max_length=1000)
    evidence_refs: list[str] = Field(default_factory=list, max_length=50)
    outcome_status: str = "verified"
    limitations: list[str] = Field(default_factory=list, max_length=20)
    learning: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    follow_up: dict[str, Any] | None = None


class CasePriorityPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    expected_version: int = Field(ge=1)
    impact: float = Field(ge=0, le=1)
    urgency: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    cost: float = Field(ge=0, le=1)
    effort: float = Field(ge=0, le=1)
    criticality: float = Field(default=0, ge=0, le=1)


class CaseRecurrencePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    recurrence_key: str = Field(min_length=1, max_length=160)
    reason: str = Field(min_length=1, max_length=1000)
    evidence_refs: list[str] = Field(min_length=1, max_length=50)
    expected_version: int = Field(ge=1)


class ExperimentDraftPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    product_id: str | None = None
    hypothesis: str = Field(min_length=1, max_length=1000)
    design: str = Field(min_length=1, max_length=200)
    population: list[str] = Field(min_length=1, max_length=50)
    primary_metric: str = Field(min_length=1, max_length=120)
    guardrails: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    baseline_ref: str = Field(min_length=1, max_length=120)
    decision_rules: list[dict[str, Any]] = Field(default_factory=list, max_length=20)


class ExperimentDecisionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    decision: Literal["keep", "scale", "adjust", "stop", "revert"]
    rationale: str = Field(min_length=1, max_length=1000)
    evaluation: dict[str, Any] = Field(default_factory=dict)


class PriceLimitPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    scenarios: dict[str, Any]
    minimum_contribution: str = Field(min_length=1, max_length=40)


class LogisticsLimitPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    assessment: dict[str, Any]
    demand_units: int = Field(ge=1)


class ProgramComparePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    assessments: list[dict[str, Any]] = Field(min_length=1, max_length=20)
    need: str = Field(min_length=1, max_length=300)


class SupportReviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    dossier: dict[str, Any]
    approved: StrictBool = False


class HealthVerifyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    before: dict[str, Any]
    after: dict[str, Any]
    evidence_refs: list[str] = Field(default_factory=list, max_length=50)
    observed_at: str


class HealthCorrectionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    findings: list[dict[str, Any]] = Field(min_length=1, max_length=50)
    case_ref: str = Field(min_length=1, max_length=120)
    authorized: StrictBool = False


class MetricDerivePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    metric_id: str = Field(min_length=1, max_length=120)
    numerator_value: str
    denominator_value: str
    period: str
    source_ref: str


class ContextRegisterPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    account_name: str = Field(min_length=1, max_length=120)
    marketplace_name: str = Field(min_length=1, max_length=120)
    language: str = Field(default="en_US", max_length=20)


class IntegrationVerifyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    provider: Literal["amazon_sp_api", "amazon_sp_api_catalog", "amazon_sp_api_pricing", "amazon_sp_api_reports", "amazon_ads_api"] = "amazon_sp_api"


class AssetPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    product_id: str | None = None
    asset_type: Literal["image", "video", "aplus", "custom_template"]
    stage: Literal["brief", "produced", "validated", "published"] = "brief"
    url_or_ref: str = Field(min_length=1, max_length=500)
    evidence_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SyncRunPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    provider: str = Field(default="amazon_sp_api_reports", max_length=80)
    rows: list[dict[str, Any]] | None = None


class CatalogPricingSyncPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    asin: str = Field(min_length=10, max_length=20)
    include_catalog: StrictBool = True
    include_pricing: StrictBool = True


class NotificationDispatchPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    channel: Literal["in_app", "email", "webhook"] = "in_app"
    recipient: str = Field(min_length=1, max_length=200)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)
    quiet_hours_active: StrictBool = False
    execute_external: StrictBool = False
    authorization_ref: str | None = Field(default=None, max_length=300)


class RulesRetrievePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context: ContextPayload
    category: str | None = None
    program: str | None = None


class AuthorityStore:
    """Resolve opaque server-side authority tokens and grants from env."""

    def __init__(self, authorization: AuthorizationService | None = None) -> None:
        self.authorization = authorization or AuthorizationService()
        self._learned_scopes: dict[str, tuple[str, str, str]] = {}

    def load(self) -> AuthorizationService:
        service = AuthorizationService()
        for key, value in os.environ.items():
            if not key.startswith("AUTHORITY_") or key.endswith(("_ACCOUNTS", "_MARKETPLACES", "_OPERATIONS")):
                continue
            token = value.strip()
            if not token:
                continue
            role_key = key.removeprefix("AUTHORITY_").lower()
            configured_role = role_key.removesuffix("_token")
            role = {"viewer": "reader", "reviewer": "approver", "publisher": "operator"}.get(configured_role, configured_role)
            if role not in service.ROLE_ACTIONS:
                continue
            accounts = set(filter(None, os.getenv(f"AUTHORITY_{configured_role.upper()}_ACCOUNTS", os.getenv("AMAZON_SP_API_SELLER_ID", "")).split(",")))
            marketplaces = set(filter(None, os.getenv(f"AUTHORITY_{configured_role.upper()}_MARKETPLACES", os.getenv("AMAZON_MARKETPLACE_ID", "")).split(",")))
            operations = set(filter(None, os.getenv(f"AUTHORITY_{configured_role.upper()}_OPERATIONS", os.getenv("CONTROL_TOWER_PROJECT_ID", "")).split(",")))
            service.register(Principal(configured_role, {role}, True, operations, accounts, marketplaces))
            # Support a token list only when explicitly configured; no token is logged.
            for index, candidate in enumerate(token.split(",")):
                if index == 0:
                    setattr(service.principals[configured_role], "_token", candidate.strip())
                else:
                    principal = Principal(f"{configured_role}-{index}", {role}, True, operations, accounts, marketplaces)
                    setattr(principal, "_token", candidate.strip())
                    service.register(principal)
        return service

    def authenticate(self, token: str, context: ContextPayload, action: str, *, repo: Any | None = None) -> tuple[str, AccessContext, AuthorizationService]:
        service = self.load()
        actor = next((user_id for user_id, principal in service.principals.items() if _token_matches(getattr(principal, "_token", ''), token)), None)
        if not actor and repo is not None and hasattr(repo, "find_access_grant_by_token_hash"):
            token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            grant = repo.find_access_grant_by_token_hash(context, token_hash)
            if grant:
                if not grant.get("active"):
                    raise AuthorizationError("grant_revoked")
                role = str(grant["role"])
                actor = str(grant["user_id"])
                service.register(Principal(actor, {role}, True, {context.operation_id}, {context.account_id}, {context.marketplace_id}))
                service._permission_versions[actor] = int(grant.get("permissions_version", 1))
                access = AccessContext(context.operation_id, context.account_id, context.marketplace_id, actor, int(grant.get("permissions_version", 1)), context.currency, context.timezone)
                service.require(actor, action, access)
                return actor, access, service
        if not actor:
            raise AuthorizationError("invalid_token")
        principal = service.principals[actor]
        if not all((principal.operation_ids, principal.account_ids, principal.marketplace_ids)):
            raise AuthorizationError("context_grants_missing")
        access = AccessContext(context.operation_id, context.account_id, context.marketplace_id, actor, 1, context.currency, context.timezone)
        service.require(actor, action, access)
        return actor, access, service


bearer = HTTPBearer(auto_error=False)


def create_app(platform: WorkerPlatform | None = None, authority: AuthorityStore | None = None) -> FastAPI:
    load_dotenv(Path(__file__).resolve().parents[2] / '.env', override=False)
    store = platform or worker_platform
    authorities = authority or AuthorityStore()
    application = FastAPI(title="Team Amazon API", version="0.1.0")

    def context_auth_with_service(context: ContextPayload, request: Request, action: str, credentials: HTTPAuthorizationCredentials | None) -> tuple[str, AccessContext, AuthorizationService]:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"code": "authentication_required"})
        try:
            market = marketplace_defaults(context.marketplace_id)
            context.currency, context.timezone = market.currency, market.timezone
        except UnknownMarketplace:
            context.currency = os.getenv('AMAZON_CURRENCY', 'XXX')
            context.timezone = os.getenv('AMAZON_TIMEZONE', 'UTC')
        actor, access, auth_service = authorities.authenticate(credentials.credentials, context, action, repo=store._db() if hasattr(store, '_db') else None)
        if action != 'read' and hasattr(store, '_db'):
            store._db().append_audit(access, actor_id=actor, actor_type='human', action='authorize:' + action,
                object_type='authorization', object_id='context', result='allowed')
        return actor, access, auth_service

    def context_auth(context: ContextPayload, request: Request, action: str, credentials: HTTPAuthorizationCredentials | None) -> tuple[str, AccessContext]:
        actor, access, _service = context_auth_with_service(context, request, action, credentials)
        return actor, access

    def query_context(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC") -> ContextPayload:
        return ContextPayload(operation_id=operation_id, account_id=account_id, marketplace_id=marketplace_id, currency=currency, timezone=timezone)

    @application.exception_handler(DomainError)
    async def domain_error(_request: Request, exc: DomainError) -> JSONResponse:
        code = getattr(exc, "code", "domain_error")
        status_code = 409 if code in {"conflict", "dependency_cycle", "duplicate_sku", "pause_barrier_active", "fencing_stale", "custom_activation_correlation_conflict", "idempotency_conflict"} else 400
        if code in {"evidence_scope_denied", "evidence_quarantined", "parent_context_denied", "task_context_conflict"}:
            status_code = 403
        if code == "export_expired":
            status_code = 410
        if code.endswith("not_found"):
            status_code = 404
        return JSONResponse(status_code=status_code, content={"error": {"code": code, "message": str(exc)}})

    @application.exception_handler(AuthorizationError)
    async def authorization_error(_request: Request, exc: AuthorizationError) -> JSONResponse:
        return JSONResponse(status_code=403, content={"error": {"code": "forbidden", "message": "Acesso não autorizado."}})

    @application.exception_handler(AmazonReadError)
    async def amazon_error(_request: Request, exc: AmazonReadError) -> JSONResponse:
        code = _safe_amazon_error_code(exc.code)
        return JSONResponse(status_code=502, content={'error': {'code': code, 'message': 'A consulta Amazon falhou: ' + code}})

    @application.exception_handler(ListingAIError)
    async def ai_error(_request: Request, exc: ListingAIError) -> JSONResponse:
        return JSONResponse(status_code=502, content={'error': {'code': str(exc), 'message': 'Não foi possível gerar o rascunho: ' + str(exc)}})

    @application.exception_handler(InterviewAIError)
    async def interview_error(_request: Request, exc: InterviewAIError) -> JSONResponse:
        return JSONResponse(status_code=502, content={'error': {'code': str(exc), 'message': 'A análise não foi concluída: ' + str(exc)}})

    @application.exception_handler(UnknownMarketplace)
    async def unknown_marketplace(_request: Request, exc: UnknownMarketplace) -> JSONResponse:
        return JSONResponse(status_code=400, content={'error': {'code': 'marketplace_locale_required',
                            'message': 'Defina o idioma do listing para este marketplace na configuração do servidor.'}})

    @application.exception_handler(psycopg.Error)
    async def database_error(_request: Request, exc: psycopg.Error) -> JSONResponse:
        code = 'conflict' if isinstance(exc, psycopg.errors.UniqueViolation) else 'database_unavailable'
        return JSONResponse(status_code=409 if code == 'conflict' else 503,
                            content={'error': {'code': code, 'message': 'Operação não concluída no banco. Atualize os dados e tente novamente.'}})

    @application.exception_handler(ReportImportError)
    async def report_error(_request: Request, exc: ReportImportError) -> JSONResponse:
        return JSONResponse(status_code=400, content={'error': {'code': exc.code, 'message': str(exc), 'line': exc.line}})

    @application.exception_handler(ExposureError)
    async def exposure_error(_request: Request, exc: ExposureError) -> JSONResponse:
        return JSONResponse(status_code=400, content={'error': {'code': exc.code, 'message': 'Envelope de exposição inválido.'}})

    @application.exception_handler(AdsExposureReportError)
    async def ads_exposure_report_error(_request: Request, exc: AdsExposureReportError) -> JSONResponse:
        return JSONResponse(status_code=400, content={'error': {'code': exc.code,
                            'message': 'Relatório de exposição inválido.'}})

    @application.get("/api/health")
    def health() -> dict[str, str]:
        if hasattr(store, '_db'):
            try:
                if not store._db().health():
                    raise RuntimeError('database_unavailable')
            except Exception:
                raise HTTPException(status_code=503, detail={'code': 'database_unavailable'}) from None
        return {"status": "ok", "service": "team-amazon-api", "persistence": "postgresql" if hasattr(store, '_db') else 'test-double'}

    @application.get("/api/ready")
    def readiness() -> dict[str, Any]:
        """Readiness probe that fails closed on database or read config gaps."""
        persistence = "postgresql" if hasattr(store, "_db") else "test-double"
        if hasattr(store, "_db"):
            try:
                if not store._db().health():
                    raise RuntimeError("database_unavailable")
            except Exception:
                raise HTTPException(status_code=503, detail={"code": "database_unavailable"}) from None
        environment = dict(os.environ)
        runtime_env = getattr(store, "_amazon_runtime_env", None)
        if callable(runtime_env):
            try:
                environment.update(runtime_env())
            except Exception:
                # The preflight remains conservative when Vault is unavailable.
                pass
        report = assess_environment(environment)
        if report["status"] == "blocked_read":
            raise HTTPException(status_code=503, detail={
                "code": "configuration_incomplete",
                "message": "Ambiente não está pronto para operar.",
                "status": report["status"],
                "details": {"missing": report["missing_read"]},
            })
        return {
            "status": "ready",
            "service": "team-amazon-api",
            "persistence": persistence,
            "preflight_status": report["status"],
            "write_enabled_by_policy": report["write_enabled_by_policy"],
        }

    @application.post("/api/session")
    async def create_session(body: dict[str, Any]) -> dict[str, Any]:
        token = str(body.get("authority_token", "")).strip()
        if not token:
            raise HTTPException(status_code=400, detail={"code": "token_required"})
        service = authorities.load()
        actor = next((user_id for user_id, principal in service.principals.items() if _token_matches(getattr(principal, "_token", ''), token)), None)
        operation_id = os.getenv("CONTROL_TOWER_PROJECT_ID", "")
        account_id = os.getenv("AMAZON_SP_API_SELLER_ID", "")
        marketplace_id = os.getenv("AMAZON_MARKETPLACE_ID", "")
        permission = None
        if not actor and hasattr(store, "_db") and hasattr(store._db(), "find_access_grant_by_token_hash") and operation_id and account_id and marketplace_id:
            token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            grant = store._db().find_access_grant_by_token_hash(query_context(operation_id, account_id, marketplace_id), token_hash)
            if grant and grant.get("active"):
                actor = str(grant["user_id"])
                role = str(grant["role"])
                permission = {"reader": "read", "viewer": "read", "approver": "approve", "reviewer": "approve", "operator": "operate", "publisher": "operate", "admin": "admin"}.get(role, "read")
        if not actor:
            raise HTTPException(status_code=401, detail={"code": "invalid_token"})
        if permission is None:
            principal = service.principals[actor]
            role = next(iter(principal.roles), "viewer")
            permission = {"reader": "read", "approver": "approve", "operator": "operate", "admin": "admin"}.get(role, "read")
            op_ids = sorted(principal.operation_ids) or ([operation_id] if operation_id else [])
            acc_ids = sorted(principal.account_ids) or ([account_id] if account_id else [])
            mkt_ids = sorted(principal.marketplace_ids) or ([marketplace_id] if marketplace_id else [])
            candidates = [(op, acc, mkt) for op in op_ids for acc in acc_ids for mkt in mkt_ids if op and acc and mkt]
        else:
            candidates = [(operation_id, account_id, marketplace_id)] if operation_id and account_id and marketplace_id else []
        contexts = []
        for op, acc, mkt in candidates:
            db_ctx = None
            if hasattr(store, "_db") and hasattr(store._db(), "get_operation_context"):
                try:
                    db_ctx = store._db().get_operation_context(query_context(op, acc, mkt))
                except Exception:
                    db_ctx = None
            try:
                metadata = marketplace_defaults(mkt)
                market_name, currency, zone = metadata.name, metadata.currency, metadata.timezone
            except UnknownMarketplace:
                market_name, currency, zone = mkt, 'XXX', 'UTC'
            contexts.append({
                "operation_id": op,
                "account_id": acc,
                "marketplace_id": mkt,
                "account_name": (db_ctx or {}).get("account_name") or acc,
                "marketplace_name": (db_ctx or {}).get("marketplace_name") or market_name,
                "currency": (db_ctx or {}).get("currency") or currency,
                "timezone": (db_ctx or {}).get("timezone") or zone,
                "permission": permission,
            })
        return {"user_id": actor, "display_name": actor, "contexts": contexts}

    @application.get("/api/context")
    def get_context(operation_id: str | None = None, account_id: str | None = None, marketplace_id: str | None = None, currency: str = "USD", timezone: str = "UTC",
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        operation_id = operation_id or os.getenv("CONTROL_TOWER_PROJECT_ID")
        account_id = account_id or os.getenv("AMAZON_SP_API_SELLER_ID")
        marketplace_id = marketplace_id or os.getenv("AMAZON_MARKETPLACE_ID")
        if not operation_id or not account_id or not marketplace_id:
            raise HTTPException(status_code=400, detail={"code": "context_bootstrap_unavailable"})
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, access = context_auth(context, None, "read", credentials)
        current = {"operation_id": access.operation_id, "account_id": access.account_id,
                   "marketplace_id": access.marketplace_id, "currency": access.currency, "timezone": access.timezone}
        return {"context": current, "contexts": [current], "actor": actor}

    @application.get("/api/dashboard")
    def dashboard(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                         credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access, auth_service = context_auth_with_service(context, None, "read", credentials)
        result = store.dashboard(context)
        # The principal may have been resolved dynamically from a persisted
        # access_grant.  Resolve its roles defensively instead of assuming an
        # environment-backed principal is present in the in-memory registry.
        principal = auth_service.principals.get(actor)
        roles = set(principal.roles) if principal is not None else set()
        for proposal in result['proposals']:
            proposal['can_decide'] = bool(roles & {'admin', 'approver', 'reviewer'}) and proposal['status'] == 'draft'
        return result

    @application.get("/api/notifications")
    def notifications(operation_id: str, account_id: str, marketplace_id: str,
                      unread: bool = False, severity: str | None = None,
                      event_type: str | None = None,
                      delivery_status: Literal['pending', 'delivered', 'failed', 'suppressed', 'expired', 'unknown'] | None = None,
                      cursor: int = Query(default=0, ge=0),
                      limit: int = Query(default=50, ge=1, le=100), grouped: bool = False,
                      currency: str = "USD", timezone: str = "UTC",
                      credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.list_notifications(context, actor_id=actor, unread_only=unread,
                                          severity=severity, event_type=event_type,
                                          delivery_status=delivery_status,
                                          cursor=cursor, limit=limit, grouped=grouped)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='notification:list',
                                 object_type='notification_collection', object_id=actor, result='recorded',
                                 metadata={'unread': unread, 'severity': severity, 'event_type': event_type,
                                           'delivery_status': delivery_status,
                                           'cursor': cursor, 'limit': limit, 'grouped': grouped,
                                           'total': result.get('total', 0)})
        return result

    @application.post("/api/notifications", status_code=201)
    def create_notification(body: NotificationCreatePayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        recipient = body.recipient_id or actor
        if recipient != actor:
            raise AuthorizationError("recipient_scope_denied")
        event = {"event_id": body.event_id, "event_type": body.event_type, "severity": body.severity,
                 "title": body.title, "object_ref": body.object_ref, "occurred_at": body.occurred_at,
                 "evidence_refs": body.evidence_refs, "group_key": body.group_key}
        result = store.create_notification(body.context, event=event, recipient_id=recipient,
                                           idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='notification:create',
                                 object_type='notification', object_id=result['id'], result='recorded',
                                 metadata={'recipient_id': recipient, 'event_type': body.event_type})
        return result

    @application.post("/api/notifications/{notification_id}/read")
    def read_notification(notification_id: str, body: NotificationReadPayload,
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "read", credentials)
        result = store.mark_notification_read(body.context, notification_id, actor_id=actor,
                                              expected_version=body.expected_version)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='notification:read',
                                 object_type='notification', object_id=notification_id, result='recorded',
                                 metadata={'version': result['version']})
        return result

    @application.get("/api/notifications/{notification_id}/delivery-history")
    def notification_delivery_history(notification_id: str, operation_id: str, account_id: str,
                                      marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                                      limit: int = Query(default=50, ge=1, le=100),
                                      cursor: str | None = None,
                                      credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.notification_delivery_history(context, notification_id, actor_id=actor,
                                                     limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='notification:delivery-history',
                                 object_type='notification_delivery_history', object_id=notification_id, result='recorded',
                                 metadata={'count': len(result['items']), 'limit': limit})
        return result

    @application.post("/api/notifications/{notification_id}/delivery-preview")
    def notification_delivery_preview(notification_id: str, body: NotificationDeliveryPayload,
                                      credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.prepare_notification_delivery(body.context, notification_id,
                                                      actor_id=actor, channel=body.channel)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='notification:delivery-preview',
                                 object_type='notification_delivery', object_id=notification_id,
                                 result=result['status'], metadata={'channel': body.channel,
                                                                     'configured': result['configured']})
        return result

    @application.post("/api/notifications/{notification_id}/delivery-reconcile")
    def reconcile_notification_delivery(notification_id: str, body: NotificationDeliveryReconcilePayload,
                                         credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.reconcile_notification_delivery(body.context, notification_id,
            actor_id=actor, provider_status=body.provider_status,
            expected_version=body.expected_version)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='notification:delivery-reconcile',
                                 object_type='notification_delivery', object_id=notification_id,
                                 result=result['reconciliation']['status'],
                                 metadata={'provider_status': body.provider_status, 'version': result['version']})
        return result

    @application.get("/api/notifications/preferences")
    def notification_preferences(operation_id: str, account_id: str, marketplace_id: str,
                                 currency: str = "USD", timezone: str = "UTC",
                                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.get_notification_preferences(context, actor_id=actor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='notification:preferences-read',
                                 object_type='notification_preference', object_id=actor, result='recorded',
                                 metadata={'version': result['version']})
        return result

    @application.put("/api/notifications/preferences")
    def update_notification_preferences(body: NotificationPreferencesPayload,
                                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.update_notification_preferences(body.context, actor_id=actor, channels=body.channels,
                                                       frequency=body.frequency, quiet_hours=body.quiet_hours,
                                                       expected_version=body.expected_version)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='notification:preferences',
                                 object_type='notification_preference', object_id=actor, result='recorded',
                                 metadata={'version': result['version'], 'pending_reasons': result['pending_reasons']})
        return result

    @application.post("/api/ads/exposure/preview")
    def ads_exposure_preview(body: AdsExposurePayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "read", credentials)
        result = store.ads_exposure_preview(
            body.context, period=body.period, limit=body.limit, observed_spend=body.observed_spend,
            pending_estimates=body.pending_estimates, reservations=body.reservations,
            safety_margin=body.safety_margin, calculated_at=body.calculated_at,
            policy_revision=body.policy_revision, observed_spend_status=body.observed_spend_status,
            native_limit_verified=body.native_limit_verified,
            current_policy_revision=body.current_policy_revision or body.policy_revision,
            spend_age_seconds=body.spend_age_seconds, tolerance_seconds=body.tolerance_seconds,
            budget_envelope_ref=body.budget_envelope_ref, budget_period_start=body.budget_period_start,
            budget_period_end=body.budget_period_end)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='ads:exposure-preview',
                                 object_type='ads_exposure', object_id=body.context.operation_id,
                                 result=result['freshness']['status'],
                                 metadata={'policy_revision': body.policy_revision,
                                           'increase_blocked': result['freshness'].get('increase_blocked', True),
                                           'observed_spend_status': body.observed_spend_status,
                                           'snapshot_status': result['snapshot'].get('status'),
                                           'native_limit_verified': body.native_limit_verified,
                                           'containment': result['freshness'].get('containment'),
                                           'risk_reasons': result['freshness'].get('reasons', []),
                                           'budget_source': result.get('source'),
                                           'budget_envelope_ref': (result.get('budget_envelope') or {}).get('envelope_ref'),
                                           'spend_age_seconds': body.spend_age_seconds,
                                           'calculated_at': body.calculated_at})
        return result

    @application.post("/api/ads/exposure/report")
    def ads_exposure_report(body: AdsExposureReportPayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "read", credentials)
        result = store.ads_exposure_report(body.context, report_id=body.report_id,
                                           currency=body.currency, period=body.period,
                                           campaigns=body.campaigns)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human',
                                 action='ads:exposure-report', object_type='ads_exposure_report',
                                 object_id=body.report_id, result=result['status'],
                                 metadata={'campaign_count': len(result.get('campaigns', [])),
                                           'coverage': result.get('coverage'),
                                           'currency': result.get('currency'),
                                           'period': result.get('period')})
        return result

    @application.get("/api/ads/exposure/reports/history")
    def ads_exposure_report_history(operation_id: str, account_id: str, marketplace_id: str,
                                    currency: str = "USD", timezone: str = "UTC",
                                    limit: int = Query(default=50, ge=1, le=100),
                                    cursor: str | None = None,
                                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.ads_exposure_report_history(context, limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human',
                                 action='ads:exposure-report-history',
                                 object_type='ads_exposure_report_history', object_id=operation_id,
                                 result='recorded', metadata={'count': len(result['items']),
                                                              'limit': limit, 'cursor': cursor})
        return result

    @application.get("/api/ads/exposure/history")
    def ads_exposure_history(operation_id: str, account_id: str, marketplace_id: str,
                             currency: str = "USD", timezone: str = "UTC",
                             limit: int = Query(default=50, ge=1, le=100),
                             cursor: str | None = None,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.ads_exposure_history(context, limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='ads:exposure-history',
                                 object_type='ads_exposure_history', object_id=operation_id, result='recorded',
                                 metadata={'count': len(result['items']), 'limit': limit})
        return result

    @application.post("/api/ads/limited-tests", status_code=201)
    def prepare_limited_test(body: LimitedTestPayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.prepare_limited_test(body.context, body.product_id,
            test_id=body.test_id, region=body.region, objective=body.objective,
            targeting=body.targeting, budget=body.budget, duration=body.duration,
            stop_rules=body.stop_rules, product_evidence_refs=body.product_evidence_refs,
            actor=actor, idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='ads:limited-test-prepare',
                                 object_type='ads_test', object_id=body.test_id, result=result.get('status', 'recorded'),
                                 metadata={'evidence_id': result.get('evidence_id'), 'product_id': body.product_id})
        return result

    @application.post("/api/ads/limited-tests/{test_id}/monitor")
    def monitor_limited_test(test_id: str, body: AdsMonitoringPayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        if test_id != body.test_id:
            raise HTTPException(status_code=400, detail={"code": "test_identity_mismatch"})
        result = store.monitor_limited_test(body.context, test_id=body.test_id, currency=body.currency,
            observed_spend=body.observed_spend, observed_at=body.observed_at, limit=body.limit,
            reserved=body.reserved, tolerance_seconds=body.tolerance_seconds,
            policy_revision=body.policy_revision, current_policy_revision=body.current_policy_revision,
            increase=body.increase, authorization_ref=body.authorization_ref,
            metrics=body.metrics, actor=actor, budget_envelope_ref=body.budget_envelope_ref,
            budget_period_start=body.budget_period_start, budget_period_end=body.budget_period_end,
            budget_reservation_ref=body.budget_reservation_ref,
            idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='ads:limited-test-monitor',
                                 object_type='ads_test', object_id=body.test_id,
                                 result=result.get('adjustment', {}).get('status', 'recorded'),
                                 metadata={'evidence_id': result.get('evidence_id'),
                                           'stop_status': result.get('stop_evaluation', {}).get('status'),
                                           'budget_source': result.get('budget_source'),
                                           'budget_envelope_ref': (result.get('budget_envelope') or {}).get('envelope_ref')})
        return result

    @application.post("/api/ads/campaigns/budget", status_code=201)
    def update_ads_campaign_budget(body: AdsBudgetUpdatePayload,
                                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "execute" if body.execute_external else "prepare", credentials)
        result = store.update_ads_campaign_budget(
            body.context, campaign_id=body.campaign_id, current_budget=body.current_budget,
            daily_budget=body.daily_budget, currency=body.currency,
            observed_spend=body.observed_spend, observed_at=body.observed_at,
            limit=body.limit, reserved=body.reserved, tolerance_seconds=body.tolerance_seconds,
            policy_revision=body.policy_revision, current_policy_revision=body.current_policy_revision,
            authorization_ref=body.authorization_ref, native_limit_verified=body.native_limit_verified,
            execute_external=body.execute_external, actor=actor,
            idempotency_key=body.idempotency_key,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type='human', action='ads:campaign-budget-update',
            object_type='ads_campaign', object_id=body.campaign_id, result=str(result.get('status', 'recorded')),
            metadata={'evidence_id': result.get('evidence_id'), 'external_mutation': result.get('external_mutation', False),
                      'execute_external': body.execute_external},
        )
        return result

    @application.post("/api/ads/limited-tests/{test_id}/evaluate")
    def evaluate_limited_test(test_id: str, body: LimitedTestEvaluationPayload,
                              credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        if test_id != body.test_id:
            raise HTTPException(status_code=400, detail={"code": "test_identity_mismatch"})
        result = store.evaluate_limited_test(body.context, test_id=body.test_id, version=body.version,
            design=body.design, minimum_samples=body.minimum_samples, sample_count=body.sample_count,
            evidence_refs=body.evidence_refs, baseline_evidence_ref=body.baseline_evidence_ref,
            cost_evidence_refs=body.cost_evidence_refs,
            observed_effect=body.observed_effect,
            decision_rules=body.decision_rules, deviation=body.deviation, actor=actor,
            idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='ads:limited-test-evaluate',
                                 object_type='ads_test', object_id=body.test_id,
                                 result=result.get('status', 'recorded'),
                                 metadata={'evidence_id': result.get('evidence_id'), 'version': body.version})
        return result

    @application.get("/api/ads/limited-tests/{test_id}/history")
    def limited_test_history(test_id: str, operation_id: str, account_id: str, marketplace_id: str,
                             currency: str = "USD", timezone: str = "UTC",
                             cursor: int = Query(default=0, ge=0),
                             limit: int = Query(default=50, ge=1, le=100),
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.limited_test_history(context, test_id, limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='ads:limited-test-history',
                                 object_type='ads_test', object_id=test_id, result='recorded',
                                 metadata={'count': len(result['items']), 'cursor': cursor, 'limit': limit})
        return result

    @application.get("/api/budgets/{envelope_ref}/reservations")
    def budget_reservations(envelope_ref: str, operation_id: str, account_id: str, marketplace_id: str,
                            period_start: str, period_end: str, currency: str = "USD",
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_budget_reservations(context, envelope_ref=envelope_ref,
                                                         period_start=period_start, period_end=period_end,
                                                         currency=currency), "external_mutation": False}

    @application.get("/api/budgets/{envelope_ref}")
    def budget_envelope(envelope_ref: str, operation_id: str, account_id: str, marketplace_id: str,
                        period_start: str, period_end: str, currency: str = "USD",
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return store.get_budget_envelope(context, envelope_ref=envelope_ref, period_start=period_start,
                                         period_end=period_end, currency=currency)

    @application.post("/api/budgets/{envelope_ref}/economic-model")
    def link_budget_economic_model(envelope_ref: str, body: BudgetEconomicModelPayload,
                                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.link_budget_economic_model(body.context, envelope_ref=envelope_ref,
            period_start=body.period_start, period_end=body.period_end, currency=body.currency,
            model_ref=body.model_ref, status=body.status, valid_until=body.valid_until,
            costs_considered=body.costs_considered, gaps=body.gaps, source_refs=body.source_refs,
            actor_id=actor, expected_version=body.expected_version)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='budget:economic_model',
                                 object_type='budget_envelope', object_id=envelope_ref, result=body.status,
                                 metadata={'model_ref': body.model_ref, 'investment_ready': result['investment_ready']})
        return result

    @application.put("/api/budgets/{envelope_ref}/observation")
    def update_budget_observation(envelope_ref: str, body: BudgetObservationPayload,
                                  credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.update_budget_observation(body.context, envelope_ref=envelope_ref,
            period_start=body.period_start, period_end=body.period_end, currency=body.currency,
            observed_spend=body.observed_spend, pending_estimate=body.pending_estimate,
            observed_spend_status=body.observed_spend_status, observed_spend_at=body.observed_spend_at,
            spend_tolerance_seconds=body.spend_tolerance_seconds,
            native_limit_verified=body.native_limit_verified, expected_version=body.expected_version,
            actor_id=actor)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='budget:observation',
                                 object_type='budget_envelope', object_id=envelope_ref,
                                 result=body.observed_spend_status,
                                 metadata={'monitoring_status': result['monitoring_status'],
                                           'increase_blocked': result['increase_blocked']})
        return result

    @application.post("/api/usage", status_code=201)
    def record_usage(body: UsagePayload,
                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.record_usage(body.context, task_id=body.task_id, agent_id=body.agent_id,
                                    units=body.units, currency=body.currency, cost=body.cost,
                                    cost_status=body.cost_status, period=body.period,
                                    metadata={**body.metadata, "recorded_by": actor},
                                    idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='usage:record',
                                 object_type='usage_event', object_id=result['id'], result=body.cost_status,
                                 metadata={'task_id': body.task_id, 'agent_id': body.agent_id,
                                           'cost_available': result['cost_available'], 'cost_domain': 'ai'})
        return result

    @application.get("/api/usage")
    def list_usage(operation_id: str, account_id: str, marketplace_id: str,
                   task_id: str | None = None, period: str | None = None,
                   limit: int = Query(default=100, ge=1, le=500), currency: str = "USD",
                   timezone: str = "UTC",
                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, access = context_auth(context, None, "read", credentials)
        result = store.list_usage(context, task_id=task_id, period=period, limit=limit)
        result["permissions"] = {"actor": actor, "permissions_version": access.permissions_version,
                                  "scope": {"operation_id": access.operation_id, "account_id": access.account_id,
                                             "marketplace_id": access.marketplace_id}}
        return result

    @application.post("/api/budgets/{envelope_ref}/reservations", status_code=201)
    def reserve_budget(envelope_ref: str, body: BudgetReservationPayload,
                       credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.reserve_budget(body.context, envelope_ref=envelope_ref,
                                      period_start=body.period_start, period_end=body.period_end,
                                      currency=body.currency, amount=body.amount,
                                      reservation_ref=body.reservation_ref,
                                      idempotency_key=body.idempotency_key,
                                      limit_amount=body.limit_amount, policy_revision=body.policy_revision,
                                      actor_id=actor, observed_spend=body.observed_spend,
                                      pending_estimate=body.pending_estimate,
                                      safety_margin=body.safety_margin)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='budget:reserve',
                                 object_type='budget_reservation', object_id=result['id'], result=result['status'],
                                 metadata={'amount': result['amount'], 'external_mutation': False})
        return result

    @application.post("/api/budgets/reservations/{reservation_id}/reconcile")
    def reconcile_budget(reservation_id: str, body: BudgetReconcilePayload,
                         credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.reconcile_budget_reservation(body.context, reservation_id,
                                                     outcome=body.outcome,
                                                     expected_version=body.expected_version,
                                                     external_reference=body.external_reference)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='budget:reconcile',
                                 object_type='budget_reservation', object_id=reservation_id, result=body.outcome,
                                 metadata={'external_mutation': False})
        return result

    @application.get("/api/products")
    def products(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                 cursor: str | None = None, search: str = "", limit: int = Query(default=50, ge=1, le=100),
                       credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        page_reader = getattr(store, "list_products_page", None)
        if page_reader is None:
            # Keep lightweight contract harnesses and older adapters compatible
            # while production persistence exposes the bounded page contract.
            items = store.list_products(context)
            return {"items": items, "next_cursor": None,
                    "total": len(items), "limit": limit}
        return page_reader(context, cursor=cursor, limit=limit, search=search)

    @application.post("/api/products", status_code=201)
    def create_product(body: ProductPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = body.context_payload()
        context_auth(context, None, "prepare", credentials)
        return store.create_product(context, name=body.name,
                                    asin=body.asin, sku=body.sku, currency=context.currency, attributes=body.attributes,
                                    observed=body.observed, idempotency_key=body.idempotency_key)

    @application.post("/api/products/bulk-archive")
    def bulk_archive_products(body: ProductBulkArchivePayload,
                              credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        items = [{"product_id": item.product_id, "expected_version": item.expected_version} for item in body.items]
        bulk_reader = getattr(store, "archive_products", None)
        if bulk_reader is None:
            results = []
            conflicts = []
            for item in items:
                try:
                    results.append(store.archive_product(body.context, item["product_id"], expected_version=item["expected_version"]))
                except Exception:
                    conflicts.append({"product_id": item["product_id"], "reason": "conflict_or_not_found"})
            result = {"status": "partial" if conflicts else "completed", "items": results, "conflicts": conflicts, "external_mutation": False}
        else:
            result = bulk_reader(body.context, items=items, idempotency_key=body.idempotency_key)
        database = store._db() if hasattr(store, "_db") else None
        if database is not None and hasattr(database, "append_audit"):
            database.append_audit(body.context, actor_id=actor, actor_type="human", action="product:bulk-archive",
                                  object_type="product", object_id="bulk", result=result["status"],
                                  metadata={"requested": len(items), "archived": len(result.get("items", [])),
                                            "conflicts": len(result.get("conflicts", [])), "external_mutation": False})
        return result

    @application.get("/api/onboarding")
    def onboarding(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return store.get_onboarding(context)

    @application.post("/api/onboarding/answer")
    def onboarding_answer(body: OnboardingAnswerPayload,
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.save_onboarding_answer(
            body.context, field=body.field, value=body.value, source_type=body.source_type,
            source_ref=body.source_ref, expected_revision=body.expected_revision, actor_id=actor,
        )

    @application.post("/api/onboarding/products")
    def onboarding_products(body: OnboardingProductPayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.add_onboarding_product(
            body.context, product_id=body.product_id, asin=body.asin, sku=body.sku,
            source_ref=body.source_ref, expected_revision=body.expected_revision, actor_id=actor,
        )

    @application.post("/api/onboarding/sources")
    def onboarding_sources(body: OnboardingSourcePayload,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.add_onboarding_source(
            body.context, source_ref=body.source_ref, mode=body.mode, label=body.label,
            scope=body.scope, status=body.status, expected_revision=body.expected_revision, actor_id=actor,
        )

    @application.post("/api/onboarding/resolve")
    def onboarding_resolve(body: OnboardingResolvePayload,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.resolve_onboarding_contradiction(
            body.context, field=body.field, value=body.value, source_type=body.source_type,
            source_ref=body.source_ref, expected_revision=body.expected_revision, actor_id=actor,
        )

    @application.post("/api/onboarding/prepare-diagnostic")
    def onboarding_prepare(body: OnboardingPreparePayload,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.prepare_onboarding_diagnostic(
            body.context, command_id=body.command_id,
            expected_revision=body.expected_revision, actor_id=actor,
        )

    @application.get("/api/products/{product_id}")
    def product(product_id: str, operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                      credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(query_context(operation_id, account_id, marketplace_id, currency, timezone), None, "read", credentials)
        return store.get_product(query_context(operation_id, account_id, marketplace_id, currency, timezone), product_id)

    @application.get("/api/products/{product_id}/dossier")
    def product_dossier(product_id: str, operation_id: str, account_id: str, marketplace_id: str,
                        currency: str = "USD", timezone: str = "UTC",
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return store.get_product_dossier(context, product_id)

    @application.get("/api/products/{product_id}/offer-readiness")
    def offer_readiness(product_id: str, operation_id: str, account_id: str, marketplace_id: str,
                        region: str = Query(min_length=1, max_length=100), currency: str = "USD",
                        timezone: str = "UTC",
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return store.offer_readiness(context, product_id, region=region)

    @application.post("/api/products/{product_id}/custom/readiness")
    def custom_readiness(product_id: str, body: CustomReadinessPayload,
                         credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.custom_readiness(body.context, product_id,
            personalization_need=body.personalization_need,
            regional_availability=body.regional_availability,
            product_suitability=body.product_suitability,
            eligibility=body.eligibility, alternatives=body.alternatives)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='custom:readiness',
                                 object_type='product', object_id=product_id, result=result['status'],
                                 metadata={'evidence_id': result['evidence_id']})
        return result

    @application.get("/api/products/{product_id}/custom/readiness/history")
    def custom_readiness_history(product_id: str, operation_id: str, account_id: str,
                                 marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                                 cursor: int = Query(default=0, ge=0),
                                 limit: int = Query(default=50, ge=1, le=100),
                                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.custom_readiness_history(context, product_id, limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='custom:readiness-history',
                                 object_type='product', object_id=product_id, result='recorded',
                                 metadata={'count': len(result['items']), 'cursor': cursor, 'limit': limit})
        return result

    @application.post("/api/products/{product_id}/custom/proposals", status_code=201)
    def custom_proposal(product_id: str, body: CustomProposalPayload,
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.prepare_custom_proposal(body.context, product_id,
            proposal_id=body.proposal_id, model_version=body.model_version,
            options=body.options, pricing_rules=body.pricing_rules,
            production_handoff=body.production_handoff, captured=body.captured,
            production=body.production, costs_validated=body.costs_validated,
            logistics_validated=body.logistics_validated,
            cost_evidence_refs=body.cost_evidence_refs,
            logistics_evidence_refs=body.logistics_evidence_refs,
            rule_version=body.rule_version,
            actor=actor, idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='custom:proposal-prepare',
                                 object_type='custom_proposal', object_id=body.proposal_id,
                                 result=result.get('status', 'recorded'),
                                 metadata={'product_id': product_id, 'revision': result.get('revision'),
                                           'evidence_id': result.get('evidence_id')})
        return result

    @application.post("/api/products/{product_id}/custom/proposals/{proposal_id}/revision")
    def revise_custom_proposal(proposal_id: str, product_id: str, body: CustomProposalRevisionPayload,
                               credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        candidate = store._latest_custom_proposal(body.context, proposal_id)
        if candidate.get('product_id') != product_id:
            raise HTTPException(status_code=403, detail={'code': 'custom_context_mismatch'})
        result = store.revise_custom_proposal(body.context, proposal_id,
            expected_revision=body.expected_revision, production_spec=body.production_spec,
            rule_version=body.rule_version, actor=actor, idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='custom:proposal-revision',
                                 object_type='custom_proposal', object_id=proposal_id,
                                 result=result.get('status', 'recorded'),
                                 metadata={'product_id': product_id, 'revision': result.get('revision'),
                                           'evidence_id': result.get('evidence_id')})
        return result

    @application.post("/api/products/{product_id}/custom/proposals/{proposal_id}/approve")
    def approve_custom_proposal(proposal_id: str, product_id: str, body: CustomProposalApprovalPayload,
                                credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        candidate = store._latest_custom_proposal(body.context, proposal_id)
        if candidate.get('product_id') != product_id:
            raise HTTPException(status_code=403, detail={'code': 'custom_context_mismatch'})
        proposal = store.approve_custom_proposal(body.context, proposal_id,
            expected_revision=body.expected_revision, actor=actor,
            authorization_ref=body.authorization_ref, idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='custom:proposal-approve',
                                 object_type='custom_proposal', object_id=proposal_id, result='approved',
                                 metadata={'product_id': product_id, 'revision': proposal.get('revision'),
                                           'evidence_id': proposal.get('evidence_id')})
        return proposal

    @application.post("/api/products/{product_id}/custom/proposals/{proposal_id}/activation-check")
    def custom_activation_check(proposal_id: str, product_id: str, body: CustomActivationPayload,
                                credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        proposal = store._latest_custom_proposal(body.context, proposal_id)
        if proposal.get('product_id') != product_id:
            raise HTTPException(status_code=403, detail={'code': 'custom_context_mismatch'})
        result = store.custom_activation_check(body.context, proposal_id, actor=actor,
            authorization_ref=body.authorization_ref, correlation_id=body.correlation_id,
            current_model_version=body.current_model_version,
            current_rule_version=body.current_rule_version)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='custom:activation-check',
                                 object_type='custom_proposal', object_id=proposal_id,
                                 result=result.get('status', 'recorded'),
                                 metadata={'revision': result.get('revision'), 'evidence_id': result.get('evidence_id'),
                                           'correlation_id': body.correlation_id})
        return result

    @application.get("/api/products/{product_id}/custom/proposals/{proposal_id}/history")
    def custom_proposal_history(product_id: str, proposal_id: str, operation_id: str, account_id: str,
                                marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                                cursor: int = Query(default=0, ge=0),
                                limit: int = Query(default=50, ge=1, le=100),
                                credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.custom_proposal_history(context, product_id, proposal_id, limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='custom:proposal-history',
                                 object_type='custom_proposal', object_id=proposal_id, result='recorded',
                                 metadata={'product_id': product_id, 'count': len(result['items']),
                                           'cursor': cursor, 'limit': limit})
        return result

    @application.patch("/api/products/{product_id}")
    def update_product(product_id: str, body: ProductPatch, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        return store.update_product(body.context, product_id, expected_version=body.expected_version, name=body.name)

    @application.delete("/api/products/{product_id}")
    def delete_product(product_id: str, operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(query_context(operation_id, account_id, marketplace_id, currency, timezone), None, "prepare", credentials)
        return store.archive_product(query_context(operation_id, account_id, marketplace_id, currency, timezone), product_id)

    @application.get("/api/cases")
    def cases(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(query_context(operation_id, account_id, marketplace_id, currency, timezone), None, "read", credentials)
        return {"items": store.list_cases(query_context(operation_id, account_id, marketplace_id, currency, timezone))}

    @application.post("/api/cases", status_code=201)
    def create_case(body: CasePayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        return store.create_case(body.context, report=body.report, hypothesis=body.hypothesis,
                                 scope={"product_ids": list(body.product_ids), "period": body.period},
                                 evidence_refs=list(body.evidence_ids), idempotency_key=body.idempotency_key)

    @application.get("/api/cases/{case_id}")
    def case(case_id: str, operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(query_context(operation_id, account_id, marketplace_id, currency, timezone), None, "read", credentials)
        return store.get_case(query_context(operation_id, account_id, marketplace_id, currency, timezone), case_id)

    @application.get("/api/tasks")
    def tasks(operation_id: str, account_id: str, marketplace_id: str, case_id: str | None = None, currency: str = "USD", timezone: str = "UTC",
                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(query_context(operation_id, account_id, marketplace_id, currency, timezone), None, "read", credentials)
        return {"items": store.list_tasks(query_context(operation_id, account_id, marketplace_id, currency, timezone), case_id)}

    @application.post("/api/tasks", status_code=201)
    def create_task(body: TaskPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        return store.create_task(body.context, case_id=body.case_id, title=body.title, assignee=body.assignee,
                                 criterion=body.criterion, priority=body.priority, depends_on=body.depends_on,
                                 idempotency_key=body.idempotency_key)

    @application.post('/api/tasks/{task_id}/transition')
    def transition_task(task_id: str, body: TaskTransitionPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        actor, _access = context_auth(body.context, None, 'prepare', credentials)
        repository = store._db()
        with repository._scoped(body.context):
            task = TaskService(repository).transition(body.context, task_id, body.status, body.expected_version, body.evidence_ids)
            repository.append_audit(body.context, actor_id=actor, actor_type='human', action='task:' + body.status,
                object_type='task', object_id=task_id, result='recorded', metadata={'evidence_ids': body.evidence_ids, 'version': task['version']})
        return task

    @application.post('/api/tasks/{task_id}/reassign')
    def reassign_task(task_id: str, body: TaskReassignPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, 'prepare', credentials)
        task = store.reassign_task(body.context, task_id, assignee=body.assignee, expected_version=body.expected_version)
        store._db().append_audit(
            body.context, actor_id=actor, actor_type='human', action='task:reassign',
            object_type='task', object_id=task_id, result='recorded',
            metadata={'assignee': task['assignee'], 'version': task['version']},
        )
        return task

    @application.post('/api/evidences/upload', status_code=201)
    def upload_evidence(body: EvidenceUploadPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, 'prepare', credentials)
        result = store.upload_evidence(
            body.context, filename=body.filename, content_type=body.content_type,
            content_base64=body.content_base64, classification=body.classification,
            source_ref=body.source_ref, case_id=body.case_id, actor_id=actor,
            idempotency_key=body.idempotency_key,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type='human', action='evidence:upload',
            object_type='evidence', object_id=result['id'], result='recorded',
            metadata={'filename': result['filename'], 'content_type': result['content_type'], 'checksum': result['checksum']},
        )
        return result

    @application.get('/api/evidences/{evidence_id}/download')
    def download_evidence(evidence_id: str, operation_id: str, account_id: str, marketplace_id: str,
                          currency: str = "USD", timezone: str = "UTC",
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Response:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, 'read', credentials)
        raw, content_type, filename, checksum = store.download_evidence(context, evidence_id)
        store._db().append_audit(
            context, actor_id=actor, actor_type='human', action='evidence:download',
            object_type='evidence', object_id=evidence_id, result='allowed',
            metadata={'filename': filename, 'checksum': checksum},
        )
        return Response(
            content=raw,
            media_type=content_type,
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
                'X-Content-Type-Options': 'nosniff',
                'Cache-Control': 'no-store, max-age=0',
                'ETag': checksum,
            },
        )

    @application.post('/api/cases/{case_id}/verification')
    def verify_case(case_id: str, body: VerificationPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        actor, _access = context_auth(body.context, None, 'approve', credentials)
        case = store.get_case(body.context, case_id)
        if not case:
            raise HTTPException(status_code=404, detail={'code': 'case_not_found'})
        available = {e['id'] for e in store._db().list_evidences(body.context) if e['status'] == 'active'}
        if any(ref not in available for ref in body.evidence_refs):
            raise HTTPException(status_code=403, detail={'code': 'evidence_scope_denied'})
        evidence = store._record(body.context, 'manual:verification', {'case_id': case_id, 'verification_result': body.result,
                        'verified_by': actor, 'note': body.note, 'basis_refs': body.evidence_refs,
                        'verification_kind': 'human_review'})
        return {'status': 'recorded', 'evidence_id': evidence['id'], 'result': body.result, 'verification_kind': 'human_review'}

    @application.get("/api/proposals")
    def proposals(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(query_context(operation_id, account_id, marketplace_id, currency, timezone), None, "read", credentials)
        return {"items": store.list_proposals(query_context(operation_id, account_id, marketplace_id, currency, timezone))}

    @application.get("/api/rules")
    def rules(operation_id: str, account_id: str, marketplace_id: str, rule_ref: str | None = None,
              rule_status: str | None = None, latest_only: bool = True, currency: str = "USD",
              timezone: str = "UTC", credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_knowledge_rules(context, rule_ref=rule_ref, status=rule_status, latest_only=latest_only),
                "external_mutation": False}

    @application.post("/api/rules", status_code=201)
    def create_rule(body: KnowledgeRulePayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.create_knowledge_rule(body.context, rule_ref=body.rule_ref, source_ref=body.source_ref,
            source_kind=body.source_kind, consulted_at=body.consulted_at, scope=body.scope, status=body.status,
            summary=body.summary, support_refs=body.support_refs, affected_decisions=body.affected_decisions,
            idempotency_key=body.idempotency_key, actor_id=actor)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='knowledge_rule:create',
                                 object_type='knowledge_rule', object_id=result['id'], result='recorded',
                                 metadata={'revision': result['revision'], 'affected_decisions': result['affected_decisions']})
        return {**result, 'external_mutation': False}

    @application.post("/api/rules/{rule_id}/revision", status_code=201)
    def create_rule_revision(rule_id: str, body: KnowledgeRuleRevisionPayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.create_knowledge_rule_revision(body.context, rule_id,
            expected_revision=body.expected_revision, source_ref=body.source_ref, source_kind=body.source_kind,
            consulted_at=body.consulted_at, scope=body.scope, status=body.status, summary=body.summary,
            support_refs=body.support_refs, affected_decisions=body.affected_decisions,
            idempotency_key=body.idempotency_key, actor_id=actor)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='knowledge_rule:revision',
                                 object_type='knowledge_rule', object_id=result['id'], result='recorded',
                                 metadata={'supersedes_id': result['supersedes_id'], 'revision': result['revision'],
                                           'reassessment_required': result['reassessment_required']})
        return {**result, 'external_mutation': False}

    @application.post("/api/rules/{rule_id}/retire")
    def retire_rule(rule_id: str, body: KnowledgeRuleRetirePayload,
                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.retire_knowledge_rule(body.context, rule_id, expected_revision=body.expected_revision, actor_id=actor)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='knowledge_rule:retire',
                                 object_type='knowledge_rule', object_id=result['id'], result='recorded',
                                 metadata={'revision': result['revision']})
        return {**result, 'external_mutation': False}

    @application.post("/api/proposals", status_code=201)
    def create_proposal(body: ProposalPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        return store.create_proposal(body.context, case_id=body.case_id, offer_id=body.offer_id, desired=body.desired)

    @application.post("/api/proposals/{proposal_id}/revision", status_code=201)
    def create_proposal_revision(proposal_id: str, body: ProposalRevisionPayload,
                                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        merge_metadata: dict[str, Any] = {}
        try:
            result = store.create_proposal_revision(body.context, proposal_id,
                                                     expected_revision=body.expected_revision,
                                                     payload=body.desired,
                                                     idempotency_key=body.idempotency_key)
        except ConflictError:
            # A stale editor may provide its ancestor.  Only disjoint changes
            # are auto-merged; divergent fields remain an explicit operator
            # decision and never overwrite the current server draft.
            if body.base is None:
                raise
            proposals = store.list_proposals(body.context)
            predecessor = next((item for item in proposals if str(item.get('id')) == proposal_id), None)
            if predecessor is None:
                raise
            chain = [item for item in proposals
                     if str(item.get('case_id')) == str(predecessor.get('case_id'))
                     and str(item.get('offer_ref')) == str(predecessor.get('offer_ref'))]
            latest = max(chain, key=lambda item: int(item.get('revision', 0)), default=None)
            if latest is None or not isinstance(latest.get('payload'), dict):
                raise
            merged = merge_draft_values(body.base, body.desired, latest['payload'])
            if merged['conflicts']:
                return JSONResponse(status_code=409, content={
                    'error': {
                        'code': 'proposal_merge_conflict',
                        'message': 'A proposta foi alterada; escolha explicitamente os campos conflitantes.',
                        'details': {
                            'current_revision': latest.get('revision'),
                            'current_proposal_id': latest.get('id'),
                            'current_payload': latest.get('payload'),
                            'merged_values': merged['values'],
                            'conflicts': merged['conflicts'],
                        },
                    }
                })
            result = store.create_proposal_revision(body.context, str(latest['id']),
                                                     expected_revision=int(latest['revision']),
                                                     payload=merged['values'],
                                                     idempotency_key=body.idempotency_key)
            merge_metadata = {'merge': 'three_way', 'ancestor_revision': body.expected_revision,
                              'merged_from_revision': latest['revision']}
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='proposal:revision',
                                 object_type='proposal', object_id=result['id'], result='recorded',
                                 metadata={'supersedes_id': result['supersedes_id'], 'revision': result['revision'], **merge_metadata})
        return result

    @application.post("/api/proposals/{proposal_id}/attachments")
    def attach_proposal_evidence(proposal_id: str, body: ProposalEvidencePayload,
                                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.attach_proposal_evidence(body.context, proposal_id, revision=body.revision_id,
                                                 evidence_ids=body.evidence_ids, actor_id=actor)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='proposal:attach_evidence',
                                 object_type='proposal', object_id=proposal_id, result='recorded',
                                 metadata={'revision': body.revision_id, 'evidence_ids': result['evidence_ids']})
        return result

    @application.get("/api/proposals/{proposal_id}/attachments")
    def list_proposal_evidence(proposal_id: str, revision_id: int, operation_id: str, account_id: str,
                               marketplace_id: str, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {'items': store.list_proposal_evidence(context, proposal_id, revision=revision_id)}

    @application.post("/api/proposals/{proposal_id}/approve")
    def approve_proposal(proposal_id: str, body: ProposalApprovalPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        repository = store._db()
        with repository._scoped(body.context):
            proposal = store.approve_proposal(body.context, proposal_id, body.revision_id, payload_hash=body.payload_hash,
                                               actor_id=actor, reason=body.reason, idempotency_key=body.idempotency_key)
            repository.append_audit(body.context, actor_id=actor, actor_type='human', action='proposal:approve',
                object_type='proposal', object_id=proposal_id, result='recorded',
                metadata={'revision': body.revision_id, 'payload_hash': body.payload_hash, 'external_execution': False})
        return proposal

    @application.post("/api/proposals/{proposal_id}/reject")
    def reject_proposal(proposal_id: str, body: ProposalDecisionPayload,
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        repository = store._db()
        with repository._scoped(body.context):
            decision = store.decide_proposal(body.context, proposal_id, body.revision_id,
                                             payload_hash=body.payload_hash, actor_id=actor,
                                             decision='rejected', reason=body.reason,
                                             idempotency_key=body.idempotency_key)
            repository.append_audit(body.context, actor_id=actor, actor_type='human', action='proposal:reject',
                                    object_type='proposal', object_id=proposal_id, result='recorded',
                                    metadata={'revision': body.revision_id, 'payload_hash': body.payload_hash})
        return decision

    @application.post("/api/proposals/{proposal_id}/request-changes")
    def request_proposal_changes(proposal_id: str, body: ProposalDecisionPayload,
                                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        repository = store._db()
        with repository._scoped(body.context):
            decision = store.decide_proposal(body.context, proposal_id, body.revision_id,
                                             payload_hash=body.payload_hash, actor_id=actor,
                                             decision='changes_requested', reason=body.reason,
                                             idempotency_key=body.idempotency_key)
            repository.append_audit(body.context, actor_id=actor, actor_type='human', action='proposal:request_changes',
                                    object_type='proposal', object_id=proposal_id, result='recorded',
                                    metadata={'revision': body.revision_id, 'payload_hash': body.payload_hash})
        return decision

    @application.get("/api/proposals/{proposal_id}/approvals")
    def proposal_approvals(proposal_id: str, operation_id: str, account_id: str, marketplace_id: str,
                           currency: str = "USD", timezone: str = "UTC",
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_approvals(context, proposal_id=proposal_id)}

    @application.get("/api/audit")
    def audit(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
              limit: int = Query(default=50, ge=1, le=100), cursor: str | None = None,
              result: str | None = None, object_type: str | None = None, correlation_id: str | None = None,
              credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return store.list_audit_page(context, limit=limit, cursor=cursor, result=result,
                                     object_type=object_type, correlation_id=correlation_id)

    @application.get("/api/audit/stream")
    async def audit_stream(operation_id: str, account_id: str, marketplace_id: str,
                           currency: str = "USD", timezone: str = "UTC",
                           limit: int = Query(default=50, ge=1, le=100),
                           result: str | None = None, object_type: str | None = None,
                           correlation_id: str | None = None,
                           interval_seconds: int = Query(default=5, ge=1, le=30),
                           duration_seconds: int = Query(default=60, ge=1, le=300),
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> StreamingResponse:
        """Stream authorized audit snapshots as bounded Server-Sent Events.

        The endpoint deliberately has a finite duration and emits only when the
        authorized snapshot changes. This provides live updates without an
        unbounded request or an unauthenticated database listener.
        """
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)

        async def events():
            loop = asyncio.get_running_loop()
            deadline = loop.time() + duration_seconds
            previous = ""
            while True:
                page = store.list_audit_page(context, limit=limit, result=result,
                                             object_type=object_type,
                                             correlation_id=correlation_id)
                payload = {"items": page.get("items", []),
                           "next_cursor": page.get("next_cursor"),
                           "coverage": page.get("coverage", "unknown")}
                fingerprint = hashlib.sha256(
                    json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8")
                ).hexdigest()
                if fingerprint != previous:
                    previous = fingerprint
                    yield f"id: {fingerprint}\nevent: audit\ndata: {json.dumps(payload, ensure_ascii=False, default=str)}\n\n"
                remaining = deadline - loop.time()
                if remaining <= 0:
                    break
                await asyncio.sleep(min(interval_seconds, remaining))
            yield "event: complete\ndata: {}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache",
                                          "Connection": "keep-alive",
                                          "X-Accel-Buffering": "no"})

    @application.get("/api/audit/{event_id}")
    def audit_detail(event_id: str, operation_id: str, account_id: str, marketplace_id: str,
                     currency: str = "USD", timezone: str = "UTC",
                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        event = store._db().get_audit_event(context, event_id)
        if not event:
            raise HTTPException(status_code=404, detail={"code": "audit_event_not_found"})
        metadata = Redactor.value(event.get("metadata") or {})
        refs = metadata.get("basis_refs") or metadata.get("evidence_refs") or []
        if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
            raise HTTPException(status_code=403, detail={"code": "evidence_scope_denied"})
        available = {item["id"] for item in store._db().list_evidences(context) if item.get("status") == "active"}
        if any(ref not in available for ref in refs):
            raise HTTPException(status_code=403, detail={"code": "evidence_scope_denied"})
        event["metadata"] = metadata
        event["references"] = [{"id": ref, "access": "available"} for ref in refs]
        return event

    @application.post("/api/proposals/{proposal_id}/revoke")
    def revoke_proposal(proposal_id: str, body: ProposalRevocationPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        repository = store._db()
        with repository._scoped(body.context):
            result = store.revoke_proposal(body.context, proposal_id, body.revision_id, actor_id=actor,
                                            reason=body.reason, idempotency_key=body.idempotency_key)
            repository.append_audit(body.context, actor_id=actor, actor_type='human', action='proposal:revoke',
                object_type='proposal', object_id=proposal_id, result='recorded',
                metadata={'revision': body.revision_id, 'external_execution': False})
        return result

    @application.post("/api/proposals/{proposal_id}/dispatch-check")
    def check_proposal_dispatch(proposal_id: str, body: ProposalDispatchCheckPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        return store.check_dispatch(body.context, proposal_id, body.revision_id, payload=body.payload)

    @application.post("/api/executions/prepare", status_code=201)
    def prepare_execution(body: ExecutionPreparePayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        execution = store.prepare_execution(body.context, proposal_id=body.proposal_id, revision_id=body.revision_id,
                                            payload=body.payload, idempotency_key=body.idempotency_key,
                                            mode=body.mode, autonomy_rule_id=body.autonomy_rule_id)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='execution:prepare',
                                 object_type='execution', object_id=execution['id'], result='recorded',
                                 metadata={'proposal_id': body.proposal_id, 'revision': body.revision_id, 'mode': body.mode})
        return execution

    @application.get("/api/executions")
    def executions(operation_id: str, account_id: str, marketplace_id: str, proposal_id: str | None = None,
                   currency: str = "USD", timezone: str = "UTC",
                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_executions(context, proposal_id=proposal_id)}

    @application.get("/api/executions/in-flight")
    def in_flight_executions(operation_id: str, account_id: str, marketplace_id: str, proposal_id: str | None = None,
                             currency: str = "USD", timezone: str = "UTC",
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        items = store.list_in_flight_executions(context, proposal_id=proposal_id)
        return {"items": items, "count": len(items), "action_in_flight": bool(items), "external_mutation": False}

    @application.post("/api/executions/{execution_id}/send")
    def send_execution(execution_id: str, body: ExecutionSendPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        execution = store.send_execution(body.context, execution_id, expected_version=body.expected_version,
                                         idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='execution:send_assisted',
                                 object_type='execution', object_id=execution_id, result='recorded',
                                 metadata={'version': execution['version'], 'external_execution': False})
        return execution

    @application.post("/api/executions/{execution_id}/reconcile")
    def reconcile_execution(execution_id: str, body: ExecutionReconcilePayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        execution = store.reconcile_execution(body.context, execution_id, expected_version=body.expected_version,
                                              outcome=body.outcome, external_reference=body.external_reference,
                                              verification=body.verification)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='execution:reconcile',
                                 object_type='execution', object_id=execution_id, result=body.outcome,
                                 metadata={'version': execution['version'], 'external_execution': False})
        return execution

    @application.post("/api/executions/{execution_id}/compensation", status_code=201)
    def prepare_compensation(execution_id: str, body: ExecutionCompensationPayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.prepare_compensation(body.context, execution_id=execution_id,
                                            desired_after=body.desired_after,
                                            idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='execution:compensation-prepare',
                                 object_type='proposal', object_id=str(result['proposal']['id']), result='draft',
                                 metadata={'source_execution_id': execution_id, 'external_mutation': False})
        return result

    @application.post("/api/publications/prepare", status_code=201)
    def prepare_publication(body: PublicationPreparePayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        attempt = store.prepare_publication_attempt(body.context, proposal_id=body.proposal_id,
                                                    revision_id=body.revision_id, payload=body.payload,
                                                    idempotency_key=body.idempotency_key, actor_id=actor)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='publication:prepare',
                                 object_type='publication_attempt', object_id=attempt['id'], result='recorded',
                                 metadata={'proposal_id': body.proposal_id, 'revision': body.revision_id, 'external_mutation': False})
        return attempt

    @application.get("/api/publications")
    def publications(operation_id: str, account_id: str, marketplace_id: str, proposal_id: str | None = None,
                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {'items': store.list_publication_attempts(context, proposal_id=proposal_id), 'external_mutation': False}

    @application.post("/api/publications/{attempt_id}/send")
    def send_publication(attempt_id: str, body: PublicationSendPayload,
                         credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "execute" if body.execute_external else "prepare", credentials)
        attempt = store.send_publication_attempt(
            body.context, attempt_id,
            expected_version=body.expected_version,
            idempotency_key=body.idempotency_key,
            execute_external=body.execute_external,
            authorized_reference=body.authorized_reference,
        )
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='publication:send_assisted',
                                 object_type='publication_attempt', object_id=attempt_id, result=attempt['status'],
                                 metadata={'version': attempt.get('version'), 'external_mutation': attempt.get('external_mutation', False),
                                           'provider_reference': attempt.get('provider_reference')})
        return attempt

    @application.post("/api/publications/{attempt_id}/reconcile")
    def reconcile_publication(attempt_id: str, body: PublicationReconcilePayload,
                              credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        attempt = store.reconcile_publication_attempt(body.context, attempt_id,
                                                      expected_version=body.expected_version,
                                                      outcome=body.outcome,
                                                      external_reference=body.external_reference,
                                                      verification=body.verification)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='publication:reconcile',
                                 object_type='publication_attempt', object_id=attempt_id, result=attempt['status'],
                                 metadata={'version': attempt['version'], 'external_mutation': False})
        return attempt

    @application.get("/api/pause")
    def pause_state(operation_id: str, account_id: str, marketplace_id: str, currency: str = "USD", timezone: str = "UTC",
                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        context_auth(context, None, "read", credentials)
        return store.get_pause(context)

    @application.post("/api/pause/request")
    def request_pause(body: PauseRequestPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        result = store.request_pause(body.context, actor_id=actor, reason=body.reason)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='pause:request',
                                 object_type='pause_barrier', object_id=body.context.operation_id, result=result['status'],
                                 metadata={'generation': result['generation'], 'version': result['version']})
        return result

    @application.post("/api/pause/confirm")
    def confirm_pause(body: PauseVersionPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        result = store.confirm_pause(body.context, actor_id=actor, expected_version=body.expected_version)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='pause:confirm',
                                 object_type='pause_barrier', object_id=body.context.operation_id, result=result['status'],
                                 metadata={'generation': result['generation'], 'version': result['version']})
        return result

    @application.post("/api/pause/resume")
    def resume_pause(body: PauseVersionPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        result = store.resume_pause(body.context, actor_id=actor, expected_version=body.expected_version)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='pause:resume',
                                 object_type='pause_barrier', object_id=body.context.operation_id, result=result['status'],
                                 metadata={'generation': result['generation'], 'version': result['version']})
        return result

    @application.post("/api/exports/executions", status_code=201)
    def create_execution_export(body: ExecutionExportPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "read", credentials)
        export = store.create_execution_export(body.context, actor_id=actor, ttl_seconds=body.ttl_seconds,
                                               idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='export:create',
                                 object_type='export', object_id=export['id'], result='recorded',
                                 metadata={'kind': export['kind'], 'expires_at': export['expires_at']})
        return export

    @application.post("/api/exports/reports", status_code=201)
    def create_report_export(body: ReportExportPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "read", credentials)
        export = store.create_report_export(body.context, report=body.report, actor_id=actor,
                                            ttl_seconds=body.ttl_seconds, idempotency_key=body.idempotency_key)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='export:create',
                                 object_type='export', object_id=export['id'], result='recorded',
                                 metadata={'kind': export['kind'], 'expires_at': export['expires_at']})
        return export

    @application.get("/api/exports")
    def list_exports(operation_id: str, account_id: str, marketplace_id: str,
                     kind: Literal['executions', 'reports'] | None = None,
                     cursor: int = Query(default=0, ge=0),
                     limit: int = Query(default=50, ge=1, le=100),
                     currency: str = "USD", timezone: str = "UTC",
                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.list_exports(context, kind=kind, limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='export:list',
                                 object_type='export_collection', object_id=actor, result='recorded',
                                 metadata={'kind': kind, 'cursor': cursor, 'limit': limit,
                                           'count': len(result['items'])})
        return result

    @application.get("/api/exports/{export_id}")
    def get_export(export_id: str, operation_id: str, account_id: str, marketplace_id: str,
                   currency: str = "USD", timezone: str = "UTC",
                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        export = store.get_export(context, export_id)
        if not export:
            raise HTTPException(status_code=404, detail={"code": "export_not_found"})
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='export:download',
                                 object_type='export', object_id=export_id, result='recorded',
                                 metadata={'kind': export['kind'], 'expires_at': export['expires_at']})
        return JSONResponse(content=export, headers={
            'Cache-Control': 'no-store, max-age=0',
            'Content-Disposition': f'attachment; filename="team-amazon-{export["kind"]}-{export["id"]}.json"',
        })

    @application.get("/api/exports/{export_id}/download")
    def download_export_artifact(export_id: str, operation_id: str, account_id: str, marketplace_id: str,
                                 fmt: Literal["json", "csv", "xlsx", "html", "pdf"] = Query(default="json", alias="format"),
                                 currency: str = "USD", timezone: str = "UTC",
                                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Response:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        content, media_type, filename = store.render_export_download(context, export_id, fmt=fmt, actor_id=actor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='export:download-rendered',
                                 object_type='export', object_id=export_id, result='recorded',
                                 metadata={'format': fmt, 'filename': filename})
        return Response(content=content, media_type=media_type, headers={
            'Cache-Control': 'no-store, max-age=0',
            'Content-Disposition': f'attachment; filename="{filename}"',
        })

    @application.get("/api/exports/{export_id}/metadata")
    def export_metadata(export_id: str, operation_id: str, account_id: str, marketplace_id: str,
                        currency: str = "USD", timezone: str = "UTC",
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, "read", credentials)
        metadata = store.get_export_metadata(context, export_id)
        if not metadata:
            raise HTTPException(status_code=404, detail={"code": "export_not_found"})
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='export:metadata-read',
                                 object_type='export', object_id=export_id, result='recorded',
                                 metadata={'kind': metadata['kind'], 'expires_at': metadata['expires_at']})
        return metadata

    @application.post("/api/diagnostics/run")
    def diagnostics(body: DiagnosticPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        scope = ContextScope(body.context.account_id, body.context.marketplace_id, body.context.operation_id,
                             tuple(body.payload.get("product_ids", ())))
        if body.specialty.lower() == "orchestrator":
            return store.diagnose_product(body.context, str(body.payload.get('product_id', '')),
                    str(body.payload.get('objective', 'Investigar visibilidade')), body.command_id or str(uuid.uuid4()))
        return store.run_diagnostic(scope, body.specialty, body.payload)

    @application.post("/api/diagnostics")
    def diagnostics_alias(body: DiagnosticPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        return diagnostics(body, credentials)

    @application.post("/api/conversation")
    def conversation(body: ConversationPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        scope = ContextScope(body.context.account_id, body.context.marketplace_id, body.context.operation_id)
        return store.converse(scope, command_id=body.command_id, message=body.message, memory=body.memory)

    @application.post('/api/amazon/import')
    def import_amazon(body: AmazonImportPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = body.context
        actor, _access = context_auth(context, None, 'import', credentials)
        try:
            result = store.import_amazon(context, restart=body.restart)
        except AmazonReadError as exc:
            error_code = _safe_amazon_error_code(exc.code, 'amazon_import_failed')
            exc.code = error_code
            store._db().append_audit(
                context,
                actor_id=actor,
                actor_type='human',
                action='amazon:listings-import',
                object_type='amazon_import',
                object_id=context.operation_id,
                result='failed',
                metadata={'restart': body.restart, 'error_code': error_code},
            )
            raise
        except DomainError as exc:
            error_code = _safe_amazon_error_code(getattr(exc, 'code', None), 'amazon_import_failed')
            store._db().append_audit(
                context,
                actor_id=actor,
                actor_type='human',
                action='amazon:listings-import',
                object_type='amazon_import',
                object_id=context.operation_id,
                result='failed',
                metadata={'restart': body.restart, 'error_code': error_code},
            )
            raise
        store._db().append_audit(
            context,
            actor_id=actor,
            actor_type='human',
            action='amazon:listings-import',
            object_type='amazon_import',
            object_id=context.operation_id,
            result=result.get('status', 'recorded'),
            metadata={
                'restart': body.restart,
                'imported_count': result.get('imported_count', 0),
                'has_more': bool(result.get('has_more', False)),
            },
        )
        return result

    @application.post('/api/amazon/import/preview')
    def preview_amazon_import(body: AmazonImportPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        actor, _access = context_auth(body.context, None, 'read', credentials)
        try:
            result = store.preview_amazon_import(body.context, restart=body.restart)
        except (AmazonReadError, DomainError) as exc:
            error_code = _safe_amazon_error_code(getattr(exc, 'code', None), 'amazon_import_preview_failed')
            store._db().append_audit(body.context, actor_id=actor, actor_type='human',
                                     action='amazon:listings-import-preview', object_type='amazon_import',
                                     object_id=body.context.operation_id, result='failed',
                                     metadata={'restart': body.restart, 'error_code': error_code})
            raise
        store._db().append_audit(body.context, actor_id=actor, actor_type='human',
                                 action='amazon:listings-import-preview', object_type='amazon_import',
                                 object_id=body.context.operation_id, result='preview',
                                 metadata={'restart': body.restart, 'items_seen': result['items_seen'],
                                           'new_count': result['new_count'], 'update_count': result['update_count'],
                                           'conflict_count': result['conflict_count'], 'has_more': result['has_more']})
        return result

    @application.post('/api/reports/import')
    def import_report(body: ReportPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        actor, _access = context_auth(body.context, None, 'import', credentials)
        result = store.import_report(body.context, body.csv_text, body.name, body.expected_checksum)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='report:import',
                                 object_type='report', object_id=result.get('evidence_id', body.name),
                                 result=result.get('status', 'recorded'),
                                 metadata={'checksum': result.get('checksum'), 'rows_count': result.get('rows_count', 0)})
        return result

    @application.post('/api/reports/preview')
    def preview_report(body: ReportPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        actor, _access = context_auth(body.context, None, 'read', credentials)
        result = store.preview_report(body.context, body.csv_text)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='report:preview',
                                 object_type='report', object_id=result.get('checksum', 'preview'), result='recorded',
                                 metadata={'checksum': result.get('checksum'), 'rows_count': result.get('rows_count', 0)})
        return result

    @application.get('/api/reports/history')
    def report_history(operation_id: str, account_id: str, marketplace_id: str,
                       currency: str = "USD", timezone: str = "UTC",
                       cursor: int = Query(default=0, ge=0),
                       limit: int = Query(default=50, ge=1, le=100),
                       credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = query_context(operation_id, account_id, marketplace_id, currency, timezone)
        actor, _access = context_auth(context, None, 'read', credentials)
        result = store.report_history(context, limit=limit, cursor=cursor)
        store._db().append_audit(context, actor_id=actor, actor_type='human', action='report:history',
                                 object_type='report_collection', object_id=actor, result='recorded',
                                 metadata={'count': len(result.get('items', [])), 'cursor': cursor,
                                           'limit': limit, 'coverage': result.get('coverage')})
        return result

    @application.post('/api/reports/compare')
    def compare_reports(body: ReportComparisonPayload,
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, 'read', credentials)
        result = store.compare_reports(body.context, report_id=body.report_id, period=body.period,
            baseline=body.baseline, current=body.current, metric_ref=body.metric_ref,
            confounders=body.confounders, evidence_refs=body.evidence_refs)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='report:compare',
                                 object_type='report', object_id=body.report_id, result=result['status'],
                                 metadata={'evidence_count': len(result.get('evidence_refs', [])),
                                           'causal_claim': result.get('causal_claim', False)})
        return result

    @application.post('/api/pilot/qualify')
    def qualify_pilot_route(body: PilotQualificationPayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, 'approve', credentials)
        result = store.qualify_pilot(body.context, isolation_verified=body.isolation_verified,
            access_denial_verified=body.access_denial_verified,
            secret_redaction_verified=body.secret_redaction_verified,
            audit_verified=body.audit_verified, restore_verified=body.restore_verified,
            external_actions_unknown=body.external_actions_unknown,
            evidence_refs=body.evidence_refs, actor_id=actor)
        store._db().append_audit(body.context, actor_id=actor, actor_type='human', action='pilot:qualify',
                                 object_type='pilot_release', object_id=body.context.operation_id,
                                 result=result['status'], metadata={'blockers': result['blockers'],
                                                                    'evidence_refs': result['evidence_refs']})
        return result

    @application.get('/api/integrations/status')
    def integration_status(operation_id: str, account_id: str, marketplace_id: str,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = query_context(operation_id, account_id, marketplace_id)
        actor, _access = context_auth(context, None, 'read', credentials)
        evidence = store._db().list_evidences(context)
        imports = [e for e in evidence if e['source_type'] == 'amazon:listings-items']
        last_import = max((e['collected_at'] for e in imports), default=None)
        checkpoint = store._db().get_checkpoint(context, 'amazon:listings')
        raw_error_code = checkpoint.get('last_error_code') if checkpoint else None
        safe_error_code = (raw_error_code if isinstance(raw_error_code, str)
                           and 0 < len(raw_error_code) <= 100
                           and all(char.isalnum() or char in '_:-' for char in raw_error_code)
                           else ('sync_failed' if raw_error_code else None))
        raw_status = checkpoint.get('status') if checkpoint else None
        sync_status = (raw_status if raw_status in {'partial', 'failed', 'completed'}
                       else ('sync_failed' if checkpoint else 'not_started'))
        raw_items_seen = checkpoint.get('items_seen') if checkpoint else 0
        items_seen = (raw_items_seen if isinstance(raw_items_seen, int)
                      and not isinstance(raw_items_seen, bool) and raw_items_seen >= 0 else 0)
        raw_cursor = checkpoint.get('next_token') if checkpoint else None
        has_more = (sync_status in {'partial', 'failed'}
                    and isinstance(raw_cursor, str) and bool(raw_cursor.strip()))
        runtime_env = SecretVaultProvider().resolved_environment((
            'AMAZON_SP_API_CLIENT_ID', 'AMAZON_SP_API_CLIENT_SECRET',
            'AMAZON_SP_API_REFRESH_TOKEN', 'AMAZON_SP_API_SELLER_ID',
            'AMAZON_MARKETPLACE_ID', 'AMAZON_SP_API_AWS_ACCESS_KEY',
            'AMAZON_SP_API_AWS_SECRET_KEY', 'AMAZON_SP_API_AWS_SESSION_TOKEN',
            'AMAZON_SP_API_AWS_REGION',
        ))
        try:
            marketplace_defaults(marketplace_id)
            amazon_settings = AmazonSettings.from_env(runtime_env)
            configured = (amazon_settings.seller_id == account_id
                          and amazon_settings.marketplace_id == marketplace_id)
        except (AmazonReadError, UnknownMarketplace):
            configured = False
        write_capability = next(
            (item for item in build_capabilities_matrix(
                account_id, marketplace_id, runtime_env, listings_read_configured=configured)
             if item.get('id') == 'amazon:listings-write'),
            {},
        )
        result = {'amazon': {'configured': configured,
                    'mode': 'controlled_write' if write_capability.get('configured') else 'read_only',
                    'write_mode': write_capability.get('write_mode', 'not_supported'),
                    'write_blockers': list(write_capability.get('limitations') or []),
                    'last_import_at': last_import,
                    'sync_status': sync_status,
                    'has_more': has_more,
                    'items_seen': items_seen,
                    'last_error_code': safe_error_code},
                'openai': {'configured': bool(SecretVaultProvider().resolve('OPENAI_API_KEY'))},
                'database': {'connected': store._db().health()}}
        store._db().append_audit(
            context,
            actor_id=actor,
            actor_type='human',
            action='integration:status',
            object_type='integration_status',
            object_id=operation_id,
            result=result['amazon']['sync_status'],
            metadata={
                'amazon_configured': result['amazon']['configured'],
                'write_mode': result['amazon']['write_mode'],
                'write_blockers': result['amazon']['write_blockers'],
                'sync_status': result['amazon']['sync_status'],
                'has_more': result['amazon']['has_more'],
                'items_seen': result['amazon']['items_seen'],
                'last_error_code': result['amazon']['last_error_code'],
                'database_connected': result['database']['connected'],
            },
        )
        return result

    @application.get('/api/integrations/capabilities')
    def integration_capabilities(operation_id: str, account_id: str, marketplace_id: str,
                                  credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = query_context(operation_id, account_id, marketplace_id)
        actor, _access = context_auth(context, None, 'read', credentials)
        result = store.integration_capabilities_matrix(context)
        capability = result['items'][0]
        configured = bool(capability['configured'])
        store._db().append_audit(
            context,
            actor_id=actor,
            actor_type='human',
            action='integration:capabilities',
            object_type='integration_capability',
            object_id=capability['id'],
            result=result['coverage'],
            metadata={
                'provider': capability['provider'],
                'read_mode': capability['read_mode'],
                'write_mode': capability['write_mode'],
                'source': capability['source'],
                'limitations': capability['limitations'],
                'configured': configured,
                'coverage': result['coverage'],
                'capability_count': len(result['items']),
            },
        )
        return result

    @application.post('/api/integrations/verify')
    def verify_integration(body: IntegrationVerifyPayload,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, 'read', credentials)
        result = store.verify_integration(body.context, provider=body.provider)
        evidence_id = None
        if hasattr(store._db(), 'create_evidence'):
            evidence = store._record(
                body.context,
                source=f'amazon:integration-verify:{body.provider}',
                payload={
                    'provider': body.provider, 'status': result.get('status'),
                    'error_code': result.get('error_code'), 'http_status': result.get('http_status'),
                    'items_seen': result.get('items_seen', 0), 'external_mutation': False,
                },
                idempotency_key=f'amazon:integration-verify:{body.provider}:{datetime.now(timezone.utc).isoformat()}',
            )
            evidence_id = evidence.get('id')
            result = {**result, 'evidence_id': evidence_id}
        store._db().append_audit(
            body.context, actor_id=actor, actor_type='human', action='integration:verify',
            object_type='integration', object_id=body.provider, result=result['status'],
            metadata={'error_code': result.get('error_code'), 'items_seen': result.get('items_seen', 0),
                      'evidence_id': evidence_id,
                      'external_mutation': False},
        )
        return result

    @application.post('/api/products/{product_id}/listing-draft')
    def listing_draft(product_id: str, body: ListingDraftPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = body.context
        actor, _access = context_auth(context, None, 'prepare', credentials)
        if body.product_id is not None and body.product_id != product_id:
            raise HTTPException(status_code=400, detail={'code': 'product_identity_mismatch'})
        key = str(body.idempotency_key or uuid.uuid4())
        try:
            try:
                result = store.listing_draft(context, product_id, key, attributes=body.attributes)
            except TypeError:
                # Keep lightweight contract adapters compatible with the enriched
                # production signature while they are upgraded.
                result = store.listing_draft(context, product_id, key)
        except AmazonReadError as exc:
            error_code = _safe_amazon_error_code(exc.code, 'amazon_listing_draft_failed')
            exc.code = error_code
            store._db().append_audit(
                context, actor_id=actor, actor_type='human', action='amazon:listing-draft',
                object_type='listing_draft', object_id=product_id, result='failed',
                metadata={'error_code': error_code, 'idempotency_key_hash': _idempotency_key_hash(key)},
            )
            raise
        except DomainError as exc:
            error_code = _safe_amazon_error_code(getattr(exc, 'code', None), 'amazon_listing_draft_failed')
            store._db().append_audit(
                context, actor_id=actor, actor_type='human', action='amazon:listing-draft',
                object_type='listing_draft', object_id=product_id, result='failed',
                metadata={'error_code': error_code, 'idempotency_key_hash': _idempotency_key_hash(key)},
            )
            raise
        store._db().append_audit(
            context, actor_id=actor, actor_type='human', action='amazon:listing-draft',
            object_type='listing_draft', object_id=product_id, result='prepared',
            metadata={'idempotency_key_hash': _idempotency_key_hash(key),
                      'status': result.get('status') if isinstance(result, dict) else None},
        )
        return result

    @application.get('/api/products/{product_id}/economics')
    def economics(product_id: str, operation_id: str, account_id: str, marketplace_id: str,
                  credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, 'read', credentials)
        return store.economics(context, product_id)

    @application.post('/api/products/{product_id}/economics')
    def estimate_economics(product_id: str, body: EconomicsPayload,
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        actor, _access = context_auth(body.context, None, 'prepare', credentials)
        return store.estimate_economics(body.context, product_id, body.inputs, actor)

    @application.post('/api/products/{product_id}/pricing-scenarios')
    def pricing_scenarios(product_id: str, body: PricingScenariosPayload,
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        actor, _access = context_auth(body.context, None, 'prepare', credentials)
        return store.pricing_scenarios(body.context, product_id, scenarios=body.scenarios,
                                       evidence_refs=body.evidence_refs,
                                       logistics_options=body.logistics_options,
                                       personalization_required=body.personalization_required,
                                       actor=actor, idempotency_key=body.idempotency_key)

    @application.post('/api/products/{product_id}/commercial-change')
    def prepare_commercial_change(product_id: str, body: CommercialChangePayload,
                                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, 'prepare', credentials)
        return store.prepare_commercial_change(body.context, product_id,
            proposed_price=body.proposed_price, effective_from=body.effective_from,
            effective_until=body.effective_until, verification_plan=body.verification_plan,
            expected_economic_version=body.expected_economic_version,
            idempotency_key=body.idempotency_key, actor=actor)

    @application.get('/api/products/{product_id}/recommendations')
    def recommendations(product_id: str, operation_id: str, account_id: str, marketplace_id: str,
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, 'read', credentials)
        product = store.get_product(context, product_id)
        observed = product.get('observed', {})
        snapshot = {'listing_issues': [i for i in observed.get('issues', []) if i.get('severity') == 'ERROR']}
        if observed.get('summaries'):
            snapshot['buyable'] = any('BUYABLE' in s.get('status', []) for s in observed['summaries'])
        quantities = [item['quantity'] for item in observed.get('fulfillmentAvailability', []) if isinstance(item.get('quantity'), (int, float))]
        if quantities:
            snapshot['inventory'] = sum(quantities)
        records = store._db().list_evidences(context)
        financials = [e for e in records if e['source_type'] == 'operator:economics' and e['metadata'].get('product_id') == product_id]
        costs = None
        if financials:
            latest = max(financials, key=lambda e: e['collected_at'])
            inputs = EconomicInputs.model_validate(latest['metadata']['inputs'])
            if inputs.currency == context.currency:
                costs = {'price': float(inputs.price), 'unit_cost': float(inputs.unit_cost + inputs.shipping + inputs.taxes + inputs.packaging),
                         'fees': float(inputs.fees), 'currency': inputs.currency}
                snapshot['evidence_refs'] = [latest['id']]
        return {'product_id': product_id, 'recommendations': [recommend_ads(snapshot, costs=costs).to_dict(),
                    recommend_custom(snapshot, personalization_need=None, costs=costs).to_dict()]}

    @application.get('/api/products/{product_id}/requirements')
    def category_requirements(product_id: str, operation_id: str, account_id: str, marketplace_id: str,
                              credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        context = query_context(operation_id, account_id, marketplace_id)
        actor, _access = context_auth(context, None, 'read', credentials)
        try:
            result = store.category_requirements(context, product_id)
        except AmazonReadError as exc:
            error_code = _safe_amazon_error_code(exc.code, 'amazon_category_requirements_failed')
            exc.code = error_code
            store._db().append_audit(
                context,
                actor_id=actor,
                actor_type='human',
                action='amazon:category-requirements',
                object_type='product_category_requirements',
                object_id=product_id,
                result='failed',
                metadata={'error_code': error_code},
            )
            raise
        except DomainError as exc:
            error_code = _safe_amazon_error_code(getattr(exc, 'code', None), 'amazon_category_requirements_failed')
            store._db().append_audit(
                context,
                actor_id=actor,
                actor_type='human',
                action='amazon:category-requirements',
                object_type='product_category_requirements',
                object_id=product_id,
                result='failed',
                metadata={'error_code': error_code},
            )
            raise
        store._db().append_audit(
            context,
            actor_id=actor,
            actor_type='human',
            action='amazon:category-requirements',
            object_type='product_category_requirements',
            object_id=product_id,
            result=result.get('status', 'recorded'),
            metadata={
                'product_type': result.get('product_type'),
                'schema_version': result.get('schema_version'),
                'evidence_id': result.get('evidence_id'),
                'required_count': len(result.get('required_fields', [])),
                'missing_count': len(result.get('missing_fields', [])),
            },
        )
        return result

    @application.get("/api/agents/jobs")
    def list_agent_jobs(operation_id: str, account_id: str, marketplace_id: str,
                        status: str | None = None, case_id: str | None = None,
                        credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_agent_jobs(context, status=status, case_id=case_id), "external_mutation": False}

    @application.post("/api/agents/jobs", status_code=201)
    def enqueue_agent_job(body: AgentJobPayload,
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        job = store.enqueue_agent_job(
            body.context, specialty=body.specialty, payload=body.payload,
            case_id=body.case_id, task_id=body.task_id, agent_version=body.agent_version,
            idempotency_key=body.idempotency_key,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="agent_job:enqueue",
            object_type="agent_job", object_id=job["id"], result="recorded",
            metadata={"specialty": job["specialty"], "status": job["status"]},
        )
        return job

    @application.post("/api/agents/jobs/{job_id}/run")
    def run_agent_job(job_id: str, body: AgentJobVersionPayload,
                      credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        job = store.run_agent_job(body.context, job_id, expected_version=body.expected_version, actor_id=actor)
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="agent_job:run",
            object_type="agent_job", object_id=job_id, result=job["status"],
            metadata={"usage_event_id": job.get("usage_event_id"), "steps": job.get("steps"), "external_mutation": False},
        )
        return job

    @application.post("/api/agents/jobs/{job_id}/cancel")
    def cancel_agent_job(job_id: str, body: AgentJobVersionPayload,
                         credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        job = store.cancel_agent_job(body.context, job_id, expected_version=body.expected_version)
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="agent_job:cancel",
            object_type="agent_job", object_id=job_id, result="recorded", metadata={"version": job["version"]},
        )
        return job

    @application.get("/api/access/grants")
    def list_access_grants(operation_id: str, account_id: str, marketplace_id: str,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_access_grants(context), "external_mutation": False}

    @application.post("/api/access/grants", status_code=201)
    def create_access_grant(body: AccessGrantPayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "manage_access", credentials)
        grant = store.create_access_grant(
            body.context, user_id=body.user_id, display_name=body.display_name,
            role=body.role, created_by=actor, opaque_token=body.opaque_token,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="access_grant:create",
            object_type="access_grant", object_id=grant["id"], result="recorded",
            metadata={"user_id": grant["user_id"], "role": grant["role"], "permissions_version": grant["permissions_version"]},
        )
        return grant

    @application.post("/api/access/grants/{grant_id}/revoke")
    def revoke_access_grant(grant_id: str, body: AccessGrantRevokePayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "manage_access", credentials)
        grant = store.revoke_access_grant(body.context, grant_id, expected_version=body.expected_version, revoked_by=actor)
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="access_grant:revoke",
            object_type="access_grant", object_id=grant_id, result="recorded",
            metadata={"user_id": grant["user_id"], "permissions_version": grant["permissions_version"]},
        )
        return grant

    @application.get("/api/autonomy/rules")
    def list_autonomy_rules(operation_id: str, account_id: str, marketplace_id: str,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_autonomy_rules(context), "external_mutation": False}

    @application.post("/api/autonomy/rules", status_code=201)
    def configure_autonomy_rule(body: AutonomyRulePayload,
                                credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "manage_access", credentials)
        rule = store.configure_autonomy_rule(
            body.context, rule_ref=body.rule_ref, action_class=body.action_class,
            min_amount=body.min_amount, max_amount=body.max_amount, currency=body.currency, created_by=actor,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="autonomy_rule:configure",
            object_type="autonomy_rule", object_id=rule["rule_ref"], result="recorded",
            metadata={"revision": rule["revision"], "status": rule["status"]},
        )
        return rule

    @application.post("/api/autonomy/rules/{rule_ref}/simulate")
    def simulate_autonomy_rule(rule_ref: str, body: AutonomyRuleSimulatePayload,
                               credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "read", credentials)
        return store.simulate_autonomy_rule(body.context, rule_ref=rule_ref, action_class=body.action_class, amount=body.amount)

    @application.post("/api/autonomy/rules/{rule_ref}/revoke")
    def revoke_autonomy_rule(rule_ref: str, body: AutonomyRuleRevokePayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "manage_access", credentials)
        rule = store.revoke_autonomy_rule(body.context, rule_ref, expected_version=body.expected_version)
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="autonomy_rule:revoke",
            object_type="autonomy_rule", object_id=rule_ref, result="recorded",
            metadata={"revision": rule["revision"]},
        )
        return rule

    @application.get("/api/ops/posture")
    def ops_posture(operation_id: str, account_id: str, marketplace_id: str,
                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return store.get_ops_posture(context)

    @application.get("/api/ops/preflight")
    def ops_preflight(operation_id: str, account_id: str, marketplace_id: str,
                      credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        actor, _access = context_auth(context, None, "read", credentials)
        result = store.get_deployment_preflight(context)
        store._db().append_audit(
            context, actor_id=actor, actor_type="human", action="ops:preflight",
            object_type="deployment_preflight", object_id=operation_id, result=result["status"],
            metadata={"missing_read": result["missing_read"], "missing_write": result["missing_write"],
                      "secrets_exposed": False},
        )
        return result

    @application.get("/api/ops/incidents")
    def ops_incidents(operation_id: str, account_id: str, marketplace_id: str,
                      credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_ops_incidents(context), "restore_gates": store.list_restore_gates(context) if hasattr(store._db(), "list_restore_gates") else []}

    @application.post("/api/ops/incidents/triage", status_code=201)
    def ops_incident_triage(body: IncidentTriagePayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.triage_and_record_incident(
            body.context,
            event={
                "incident_id": body.incident_id, "observed_at": body.observed_at,
                "severity": body.severity, "source": body.source, "summary": body.summary,
                "evidence_refs": body.evidence_refs, "next_action": body.next_action,
            },
            access_allowed=True, actor_id=actor,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="ops:incident-triage",
            object_type="ops_incident", object_id=body.incident_id, result=result["status"],
            metadata={"route": result["route"], "escalation_required": result["escalation_required"]},
        )
        return result

    @application.post("/api/ops/restore-gate")
    def ops_restore_gate(body: RestoreGatePayload,
                         credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        result = store.evaluate_restore_gate(
            body.context, backup_ref=body.backup_ref, backup_status=body.backup_status,
            restore_status=body.restore_status, external_state_known=body.external_state_known,
            audit_preserved=body.audit_preserved, actor_id=actor,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="ops:restore-gate",
            object_type="ops_restore_gate", object_id=body.backup_ref, result=result["status"],
            metadata={"blockers": result["blockers"]},
        )
        return result

    @application.post("/api/ops/retention/sweep")
    def ops_retention_sweep(body: RetentionSweepPayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "manage_access", credentials)
        result = store.sweep_retention(body.context, dry_run=body.dry_run)
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="ops:retention-sweep",
            object_type="retention", object_id=body.context.operation_id, result="recorded",
            metadata={"dry_run": body.dry_run, "expired_exports_found": result["expired_exports_found"]},
        )
        return result

    @application.post("/api/account-health/assess")
    def assess_account_health_route(body: AccountHealthPayload,
                                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.assess_account_health(
            body.context,
            facts={
                "observed_at": body.observed_at, "access": body.access,
                "notices": body.notices, "rules": body.rules, "documents": body.documents,
            },
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="account_health:assess",
            object_type="account_health", object_id=body.context.account_id, result=result.get("status", "recorded"),
            metadata={"evidence_id": result.get("evidence_id")},
        )
        return result

    @application.post("/api/programs/support/assess")
    def assess_program_support_route(body: ProgramSupportPayload,
                                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        result = store.assess_program_and_support(
            body.context,
            assessment_id=body.assessment_id, program=body.program, need=body.need,
            availability=body.availability, eligibility=body.eligibility,
            evidence_refs=body.evidence_refs, economics_ref=body.economics_ref,
            requirements=body.requirements, support_recipient=body.support_recipient,
            support_channel=body.support_channel, support_body=body.support_body,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="program_support:assess",
            object_type="program_support", object_id=body.assessment_id,
            result=result["assessment"]["recommendation"],
            metadata={"evidence_id": result.get("evidence_id"), "external_mutation": "not_executed"},
        )
        return result

    # --- Pontos 3, 4, 5, 6, 7: Multi-Context, Autonomia Executável, Domínio Conceitual & Conectores ---
    @application.post("/api/contexts", status_code=201)
    def register_operation_context(body: ContextRegisterPayload,
                                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "manage_access", credentials)
        saved = store.upsert_operation_context(body.context, account_name=body.account_name,
                                               marketplace_name=body.marketplace_name, language=body.language)
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="context:register",
                                 object_type="operation_context", object_id=body.context.marketplace_id, result="recorded")
        return saved

    @application.get("/api/contexts/available")
    def available_operation_contexts(operation_id: str, account_id: str, marketplace_id: str,
                                     limit: int = Query(default=100, ge=1, le=500),
                                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        actor, _access = context_auth(context, None, "read", credentials)
        return {"items": store.list_operation_contexts(context, limit=limit),
                "actor": actor, "external_mutation": False}

    @application.post("/api/executions/autonomous-run", status_code=201)
    def autonomous_execute_route(body: AutonomousExecutePayload,
                                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "execute", credentials)
        result = store.execute_with_autonomy(
            body.context, proposal_id=body.proposal_id, revision_id=body.revision_id,
            payload=body.payload, rule_ref=body.rule_ref, action_class=body.action_class,
            amount=body.amount, actor_id=actor, idempotency_key=body.idempotency_key,
        )
        store._db().append_audit(
            body.context, actor_id=actor, actor_type="human", action="execution:autonomous",
            object_type="execution", object_id=result["execution"]["id"], result="recorded",
            metadata={"rule_ref": body.rule_ref, "autonomy_rule_id": result["autonomy_rule_id"]},
        )
        return result

    @application.post("/api/products/{product_id}/inspect")
    def inspect_product_route(product_id: str, body: ProductInspectPayload,
                              credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        res = store.inspect_product_catalog(body.context, product_id, {
            "expected": body.expected, "links": body.links, "fields": body.fields,
            "assets": body.assets, "variation_family": body.variation_family,
            "refresh_external": body.refresh_external,
        })
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="catalog:inspect",
                                 object_type="product", object_id=product_id, result="recorded",
                                 metadata={"evidence_id": res.get("evidence_id")})
        return res

    @application.post("/api/listings/diff-preview")
    def preview_listing_diff_route(body: ListingDiffPreviewPayload,
                                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "read", credentials)
        return store.preview_listing_diff(
            body.context, product_id=body.product_id, proposed_payload=body.proposed_payload,
            expected_base_version=body.expected_base_version, proposal_id=body.proposal_id,
        )

    @application.post("/api/rules/retrieve")
    def retrieve_rules_route(body: RulesRetrievePayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "read", credentials)
        return store.retrieve_context_rules(body.context, category=body.category, program=body.program)

    @application.post("/api/diagnostics/{case_id}/review")
    def diagnostic_review_route(case_id: str, body: DiagnosticReviewPayload,
                                credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        res = store.review_diagnostic_hypothesis(
            body.context, case_id, action=body.action, objective=body.objective,
            hypothesis_id=body.hypothesis_id, statement=body.statement, classification=body.classification,
            explanation=body.explanation, field=body.field, selected_fact_id=body.selected_fact_id,
            rationale=body.rationale, evidence_refs=body.evidence_refs,
        )
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="diagnostic:review",
                                 object_type="case", object_id=case_id, result="recorded")
        return res

    @application.post("/api/cases/{case_id}/transition")
    def transition_case_route(case_id: str, body: CaseTransitionPayload,
                              credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        res = store.transition_case_lifecycle(
            body.context, case_id, target_status=body.target_status, expected_version=body.expected_version,
            actor_id=actor, reason=body.reason, resolution_summary=body.resolution_summary,
            evidence_refs=body.evidence_refs, outcome_status=body.outcome_status,
            limitations=body.limitations, learning=body.learning, follow_up=body.follow_up,
        )
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="case:transition",
                                 object_type="case", object_id=case_id, result=res["case"]["status"])
        return res

    @application.post("/api/cases/{case_id}/tasks/{task_id}/prioritize")
    def prioritize_case_task_route(case_id: str, task_id: str, body: CasePriorityPayload,
                                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.prioritize_case_task(body.context, case_id, task_id=task_id, expected_version=body.expected_version,
                                          impact=body.impact, urgency=body.urgency, confidence=body.confidence,
                                          cost=body.cost, effort=body.effort, criticality=body.criticality,
                                          actor_id=actor, correlation_id=f"priority-{case_id}-{task_id}-v{body.expected_version}")

    @application.post("/api/cases/{case_id}/recurrences")
    def record_case_recurrence_route(case_id: str, body: CaseRecurrencePayload,
                                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.record_case_recurrence(body.context, case_id, recurrence_key=body.recurrence_key,
                                            reason=body.reason, evidence_refs=body.evidence_refs,
                                            expected_version=body.expected_version, actor_id=actor,
                                            correlation_id=f"recurrence-{case_id}-{body.recurrence_key}")

    @application.post("/api/experiments/draft", status_code=201)
    def draft_experiment_route(body: ExperimentDraftPayload,
                               credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        res = store.draft_and_authorize_experiment(
            body.context, product_id=body.product_id, hypothesis=body.hypothesis, design=body.design,
            population=body.population, primary_metric=body.primary_metric,
            guardrails=body.guardrails, baseline_ref=body.baseline_ref, decision_rules=body.decision_rules,
        )
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="experiment:draft",
                                 object_type="experiment", object_id=str(res["experiment"].get("id") or res["experiment"].get("experiment_id")), result="recorded")
        return res

    @application.post("/api/experiments/{experiment_id}/decision")
    def experiment_decision_route(experiment_id: str, body: ExperimentDecisionPayload,
                                  credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        res = store.record_experiment_decision_record(
            body.context, experiment_id=experiment_id, reviewer_id=actor,
            decision=body.decision, rationale=body.rationale, evaluation=body.evaluation,
        )
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="experiment:decision",
                                 object_type="experiment", object_id=experiment_id, result=body.decision)
        return res

    @application.post("/api/pricing-scenarios/limit")
    def price_limit_route(body: PriceLimitPayload,
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.propose_commercial_price_limit(
            body.context, scenarios=body.scenarios, minimum_contribution=body.minimum_contribution, approver_ref=actor,
        )

    @application.post("/api/offer-readiness/limits")
    def logistics_limits_route(body: LogisticsLimitPayload,
                               credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "prepare", credentials)
        return store.propose_logistics_operational_limits(body.context, assessment=body.assessment, demand_units=body.demand_units)

    @application.post("/api/programs/compare")
    def compare_programs_route(body: ProgramComparePayload,
                               credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "read", credentials)
        return store.compare_amazon_programs(body.context, assessments=body.assessments, need=body.need)

    @application.post("/api/programs/support/review")
    def review_support_route(body: SupportReviewPayload,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "approve", credentials)
        return store.review_support_case_dossier(body.context, dossier=body.dossier, reviewer_id=actor, approved=body.approved)

    @application.post("/api/account-health/verify")
    def verify_account_health_route(body: HealthVerifyPayload,
                                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "read", credentials)
        return store.verify_account_health_resolution(
            body.context, before=body.before, after=body.after, evidence_refs=body.evidence_refs, observed_at=body.observed_at,
        )

    @application.post("/api/account-health/correction-plan")
    def health_correction_plan_route(body: HealthCorrectionPayload,
                                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        return store.prepare_health_correction_plan(
            body.context, findings=body.findings, case_ref=body.case_ref, owner_id=actor, authorized=body.authorized,
        )

    @application.post("/api/metrics/derive")
    def derive_metric_route(body: MetricDerivePayload,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context_auth(body.context, None, "read", credentials)
        return store.derive_quality_metric(
            body.context, metric_id=body.metric_id, numerator_value=Decimal(body.numerator_value),
            denominator_value=Decimal(body.denominator_value), period=body.period, source_ref=body.source_ref,
        )

    @application.get("/api/catalog-offers")
    def catalog_offers_route(operation_id: str, account_id: str, marketplace_id: str,
                             credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return store.list_catalog_and_offers(context)

    @application.get("/api/listing-versions")
    def listing_versions_route(operation_id: str, account_id: str, marketplace_id: str,
                               product_id: str | None = None, sku: str | None = None,
                               credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_listing_versions(context, product_id=product_id, sku=sku)}

    @application.get("/api/assets")
    def list_assets_route(operation_id: str, account_id: str, marketplace_id: str, product_id: str | None = None,
                          credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_assets(context, product_id=product_id)}

    @application.post("/api/assets", status_code=201)
    def add_asset_route(body: AssetPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        asset = store.add_asset(
            body.context, product_id=body.product_id, asset_type=body.asset_type,
            stage=body.stage, url_or_ref=body.url_or_ref, evidence_id=body.evidence_id, metadata=body.metadata,
        )
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="asset:create",
                                 object_type="asset", object_id=str(asset["id"]), result="recorded")
        return asset

    @application.get("/api/metrics/series")
    def metric_series_route(operation_id: str, account_id: str, marketplace_id: str,
                            metric_name: str | None = None, start_date: str | None = None, end_date: str | None = None,
                            credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_metric_series(context, metric_name=metric_name, start_date=start_date, end_date=end_date)}

    @application.get("/api/orchestrator/sessions")
    def orchestrator_sessions_route(operation_id: str, account_id: str, marketplace_id: str,
                                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_orchestrator_sessions(context)}

    @application.post("/api/sync/run")
    def sync_run_route(body: SyncRunPayload, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "prepare", credentials)
        res = store.run_checkpoint_sync(body.context, provider=body.provider, rows=body.rows)
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="sync:checkpoint-run",
                                 object_type="sync", object_id=body.provider, result=res["status"])
        return res

    @application.post("/api/catalog-pricing/sync")
    def catalog_pricing_sync_route(body: CatalogPricingSyncPayload,
                                   credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        actor, _access = context_auth(body.context, None, "read", credentials)
        res = store.sync_catalog_pricing(body.context, asin=body.asin,
                                         include_catalog=body.include_catalog,
                                         include_pricing=body.include_pricing)
        store._db().append_audit(body.context, actor_id=actor, actor_type="human",
                                 action="sync:catalog-pricing", object_type="catalog-pricing",
                                 object_id=body.asin, result=res["status"],
                                 metadata={"evidence_id": res.get("evidence_id"),
                                           "snapshot_id": res.get("snapshot_id")})
        return res

    @application.get("/api/integrations/snapshots")
    def external_snapshots(operation_id: str, account_id: str, marketplace_id: str,
                           provider: str | None = None, limit: int = 50,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        context = query_context(operation_id, account_id, marketplace_id)
        context_auth(context, None, "read", credentials)
        return {"items": store.list_external_snapshots(context, provider=provider, limit=limit),
                "external_mutation": False}

    @application.post("/api/notifications/dispatch")
    def dispatch_notification_route(body: NotificationDispatchPayload,
                                    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict[str, Any]:
        external = body.channel in {"email", "webhook"}
        actor, _access = context_auth(body.context, None, "execute" if external and body.execute_external else "prepare", credentials)
        res = store.dispatch_notification_channel(
            body.context, channel=body.channel, recipient=body.recipient,
            subject=body.subject, body=body.body, quiet_hours_active=body.quiet_hours_active,
            execute_external=body.execute_external, authorization_ref=body.authorization_ref,
        )
        store._db().append_audit(body.context, actor_id=actor, actor_type="human", action="notification:dispatch",
                                 object_type="notification_channel", object_id=body.channel, result=res["status"])
        return res

    @application.api_route("/api", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    @application.api_route("/api/{unknown_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    async def unknown_api(unknown_path: str = '') -> JSONResponse:
        return JSONResponse(status_code=404, content={"error": {"code": "not_found", "message": "API route not found."}})

    # Static frontend is mounted last so all /api routes retain JSON semantics.
    static_dir = Path(__file__).resolve().parents[2] / "app" / "web" / "dist"
    if static_dir.exists():
        application.mount("/assets", StaticFiles(directory=str(static_dir / "assets")), name="frontend-assets")
        index_file = static_dir / "index.html"

        @application.get("/")
        async def frontend_root() -> FileResponse:
            return FileResponse(index_file)

        @application.get("/{path:path}")
        async def frontend_spa(path: str) -> FileResponse:
            candidate = (static_dir / path).resolve()
            if candidate.is_file() and static_dir.resolve() in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(index_file)

    return application


app = create_app()

