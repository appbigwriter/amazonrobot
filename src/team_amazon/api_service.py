"""HTTP service boundary over the context-bound Postgres repository.

The server default is lazy: importing ``team_amazon.api`` does not open a
database connection. Production never falls back to an in-memory store.
"""

from __future__ import annotations

from typing import Any, Mapping
from copy import deepcopy
from uuid import uuid4, uuid5, NAMESPACE_URL
import os
import base64
import hashlib
import json
import secrets
import threading
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.agents import (AccountHealthAgent, AdsAgent, CatalogAgent, ContentAgent,
                        CustomAgent, ExperimentsAgent, FinanceAgent, IntelligenceAgent,
                        LogisticsAgent, MarketAgent, ProgramsAgent, RulesAgent)
from app.agents.runtime import AgentRegistry, SessionExecutor, ToolGateway
from app.contracts import AgentSpec, ContextScope, Limits, ToolCall, ToolSpec
from app.orchestrator.core import Orchestrator

from .contracts import ConflictError, DomainError
from .account_health import (AccountHealthError, assess_account_health as _assess_account_health,
                             prepare_correction_plan as _prepare_correction_plan,
                             verify_resolution as _verify_resolution)
from .ads_readiness import AdsReadinessError, assess_readiness as _assess_ads_readiness
from .case_learning import CaseLearningError, consolidate_case_result as _consolidate_case_result
from .case_lifecycle import (CaseLifecycleError, close_case as _close_case,
                             reopen_case as _reopen_case, transition_case as _transition_case)
from .catalog_quality import CatalogQualityError, inspect_catalog as _inspect_catalog
from .connectors import (AmazonAdsApiClient, NotificationDispatcher, QuarantinedArtifactStore,
                         SecretVaultProvider, SellerCentralSupportClient, SpApiCatalogPricingClient,
                         SpApiListingsWriteClient, SpApiReportsClient, assess_ops_posture,
                         build_capabilities_matrix, render_export_artifact)
from .diagnostic_review import (DiagnosticReviewError, prepare_review as _prepare_review,
                                resolve_contradiction as _resolve_contradiction,
                                resolve_hypothesis as _resolve_hypothesis)
from .evidence import EvidenceStore
from .execution import AutonomyPolicy, AutonomyRule
from .experiment_decisions import ExperimentDecisionError, record_experiment_decision as _record_experiment_decision
from .incident_operations import IncidentOperationsError, assess_restore_gate as _assess_restore_gate, triage_incident as _triage_incident
from .listing_actions import ListingActionError, approve_listing_proposal as _approve_listing_proposal
from .listing_diff import ListingDiffError, prepare_listing_proposal as _prepare_listing_proposal, verify_listing_result as _verify_listing_result
from .listing_quality import ListingQualityError, validate_listing_package as _validate_listing_package
from .listing_variations import VariationError, validate_variation_family as _validate_variation_family
from .metric_quality import MetricObservation, MetricQualityError, derive_metric as _derive_metric
from .programs_support import (ProgramSupportError, assess_program as _assess_program,
                               compare_programs as _compare_programs,
                               prepare_support_dossier as _prepare_support_dossier,
                               review_support_dossier as _review_support_dossier)
from .publication_reconciliation import PublicationReconciliationError, reconcile_publication as _reconcile_publication
from .report_exports import ReportExportError, complete_export as _complete_export, download_export as _download_export, request_export as _request_export
from .rules import RuleError, retrieve_rules as _retrieve_rules, validate_applicability as _validate_rule_applicability
from .sync_service import CheckpointSync
from .viability import ViabilityMatrix
from .onboarding_flow import (OnboardingError, add_onboarding_product as _flow_add_product,
                              add_onboarding_source as _flow_add_source, create_onboarding_session,
                              next_onboarding_questions, prepare_diagnostic as _flow_prepare_diagnostic,
                              record_diagnostic_preparation,
                              resolve_onboarding_contradiction as _flow_resolve_contradiction,
                              save_onboarding_answer as _flow_save_answer)
from .product_dossier import ProductDossierError, build_product_dossier
from .orchestrator_bridge import OrchestratorBridge
from .persistence import PostgresPersistence
from .amazon_read import AmazonReadClient, AmazonReadError, AmazonSettings
from .listing_ai import generate_listing, ListingAIError
from .workflow import Workflow
from .marketplace import UnknownMarketplace, listing_language, marketplace_defaults
from .report_import import parse_business_report
from .result_reports import ResultReportError, build_comparison_report
from .interview_ai import InterviewAIError, advise_operation
from .amazon_schema import get_product_type_definition
from .economics import EconomicInputs, calculate_economics
from .security import Redactor
from .approval_service import ApprovalService
from .exposure import assess_freshness, build_envelope_snapshot
from .pilot_gate import PilotGateError, qualify_pilot
from .preflight import assess_environment
from .offer_readiness import (OfferReadinessError, assess_offer, compare_logistics,
                              propose_operational_limits as _propose_operational_limits)
from .pricing_scenarios import (PricingScenarioError, propose_price_limit as _propose_price_limit,
                                simulate_price_scenarios)
from .limited_test import LimitedTestError, prepare_limited_test
from .ads_monitoring import AdsMonitoringError, assess_ads_adjustment, monitor_ads_budget
from .ads_stop_rules import StopRuleError, evaluate_stop_rules
from .ads_exposure_report import AdsExposureReportError, build_ads_exposure_report
from .experiments import (ExperimentError, authorize_start as _authorize_experiment_start,
                          draft_experiment as _draft_experiment, evaluate_experiment,
                          monitor_guardrails as _monitor_guardrails)
from .custom_readiness import CustomReadinessError, assess_custom, build_custom_model
from .custom_flow import CustomFlowError, assess_custom_flow
from .custom_proposals import (CustomProposalError, approve_custom_proposal,
                               create_custom_proposal, prepare_custom_activation,
                               revise_custom_proposal)
from .notifications import NotificationError, group_notifications, prepare_delivery
from .notification_policy import NotificationPolicyError, evaluate_notification_policy


def proposal_hash(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'), default=str).encode()).hexdigest()


def _ensure_listing_identity(product: Mapping[str, Any], listing: Mapping[str, Any]) -> None:
    if not isinstance(listing, Mapping) or listing.get('sku') != product.get('sku'):
        raise DomainError('amazon_listing_identity_mismatch', 'O listing retornado não corresponde ao SKU consultado.')
    summaries = listing.get('summaries', [])
    if not isinstance(summaries, list) or any(not isinstance(summary, Mapping) for summary in summaries):
        raise DomainError('amazon_listing_identity_mismatch', 'O listing retornado possui resumo inválido.')
    actual_asins = {s.get('asin') for s in summaries if s.get('asin')}
    if product.get('asin') and actual_asins and product['asin'] not in actual_asins:
        raise DomainError('asin_sku_mismatch', 'O ASIN cadastrado não corresponde ao SKU retornado pela Amazon. Revise o vínculo antes de continuar.')


def _missing_required_attribute(value: Any) -> bool:
    return value is None or value == '' or value == [] or (isinstance(value, str) and not value.strip())


def _listing_language(context: Any) -> str:
    try:
        return listing_language(context.marketplace_id, override=os.getenv('AMAZON_LISTING_LANGUAGE'))
    except UnknownMarketplace:
        raise DomainError('unsupported_marketplace', 'O marketplace não possui contrato local validado.') from None


def _validate_import_page(page: Any, marketplace_id: str) -> Mapping[str, Any]:
    """Validate provider output before any listing can reach persistence."""
    if not isinstance(page, Mapping):
        raise DomainError('amazon_invalid_page', 'A resposta de listings Amazon possui formato inválido.')
    items = page.get('items')
    if not isinstance(items, list) or len(items) > 20:
        raise DomainError('amazon_invalid_page', 'A página de listings Amazon possui itens inválidos.')
    pagination = page.get('pagination')
    if pagination is not None and not isinstance(pagination, Mapping):
        raise DomainError('amazon_invalid_page', 'A paginação de listings Amazon possui formato inválido.')
    if isinstance(pagination, Mapping):
        next_token = pagination.get('nextToken')
        if next_token is not None and (not isinstance(next_token, str) or not next_token.strip()
                                       or len(next_token) > 2000):
            raise DomainError('amazon_invalid_page_token', 'O cursor Amazon possui formato inválido.')
    seen_skus: set[str] = set()
    for item in items:
        if not isinstance(item, Mapping):
            raise DomainError('amazon_invalid_page', 'Um listing Amazon possui formato inválido.')
        sku = item.get('sku')
        if not isinstance(sku, str) or not sku.strip() or len(sku) > 200 or sku in seen_skus:
            raise DomainError('amazon_invalid_page', 'A página de listings Amazon possui SKU inválido.')
        seen_skus.add(sku)
        summaries = item.get('summaries')
        if not isinstance(summaries, list) or not summaries:
            raise DomainError('amazon_identity_mismatch', 'A resposta Amazon possui identidade incompatível.')
        for summary in summaries:
            if not isinstance(summary, Mapping) or summary.get('marketplaceId') != marketplace_id:
                raise DomainError('amazon_identity_mismatch', 'A resposta Amazon possui identidade incompatível.')
    return page


def _serialize_exposure(value: Any) -> Any:
    """Keep Decimal money exact at the HTTP boundary."""
    from decimal import Decimal
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _serialize_exposure(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize_exposure(item) for item in value]
    return value


class WorkerPlatform:
    """Adapter used by API handlers; production persistence is Postgres."""

    def __init__(self, backend: PostgresPersistence | None = None) -> None:
        self.backend = backend
        self._generation_lock = threading.RLock()
        self._sync_lock = threading.RLock()

    def _db(self) -> PostgresPersistence:
        if self.backend is None:
            self.backend = PostgresPersistence.from_env()
        return self.backend

    @staticmethod
    def _amazon_runtime_env() -> dict[str, str]:
        """Resolve SP-API secrets once at the boundary without exposing them."""
        return SecretVaultProvider().resolved_environment((
            'AMAZON_SP_API_CLIENT_ID', 'AMAZON_SP_API_CLIENT_SECRET',
            'AMAZON_SP_API_REFRESH_TOKEN', 'AMAZON_SP_API_SELLER_ID',
            'AMAZON_MARKETPLACE_ID', 'AMAZON_SP_API_AWS_ACCESS_KEY',
            'AMAZON_SP_API_AWS_SECRET_KEY', 'AMAZON_SP_API_AWS_SESSION_TOKEN',
            'AMAZON_SP_API_AWS_REGION',
        ))

    @staticmethod
    def _llm_runtime_env() -> dict[str, str]:
        """Resolve the optional LLM key/model without bypassing the secret provider."""
        return SecretVaultProvider().resolved_environment(('OPENAI_API_KEY', 'OPENAI_MODEL'))

    def list_products(self, context: Any) -> list[dict[str, Any]]:
        return [{**p, 'state': 'observed' if p.get('observed') else 'unknown',
                 'last_observed': (p.get('observed') or {}).get('observed_at')}
                for p in self._db().list_products(context)]

    def list_products_page(self, context: Any, *, cursor: str | None = None, limit: int = 50,
                           search: str = "") -> dict[str, Any]:
        reader = getattr(self._db(), "list_products_page", None)
        if reader is None:
            items = self.list_products(context)
            term = search.strip().lower()
            if term:
                items = [item for item in items if term in " ".join(str(item.get(key) or "") for key in ("name", "asin", "sku")).lower()]
            start = int(cursor or 0) if cursor and cursor.isdigit() else 0
            page_items = items[start:start + limit]
            return {"items": page_items, "next_cursor": str(start + limit) if start + limit < len(items) else None, "total": len(items), "limit": limit}
        page = reader(context, cursor=cursor, limit=limit, search=search)
        page["items"] = [{**p, 'state': 'observed' if p.get('observed') else 'unknown',
                           'last_observed': (p.get('observed') or {}).get('observed_at')}
                          for p in page["items"]]
        return page

    def ads_exposure_preview(self, context: Any, *, period: Mapping[str, Any], limit: Any,
                             observed_spend: Any, pending_estimates: list[Mapping[str, Any]],
                             reservations: list[Mapping[str, Any]], safety_margin: Any,
                             calculated_at: str, policy_revision: str,
                             observed_spend_status: str, native_limit_verified: bool,
                             current_policy_revision: str, spend_age_seconds: int | None,
                             tolerance_seconds: int, budget_envelope_ref: str | None = None,
                             budget_period_start: str | None = None,
                             budget_period_end: str | None = None) -> dict[str, Any]:
        scope = {'operation_id': context.operation_id, 'account_id': context.account_id,
                 'marketplace_id': context.marketplace_id}
        budget_source = 'operator_input'
        budget_context: dict[str, Any] | None = None
        if budget_envelope_ref is not None:
            if not budget_period_start or not budget_period_end:
                raise DomainError('budget_period_required', 'Envelope persistido exige período completo.')
            envelope = self.get_budget_envelope(context, envelope_ref=budget_envelope_ref,
                                                period_start=budget_period_start, period_end=budget_period_end,
                                                currency=context.currency)
            budget_source = 'persisted_envelope'
            limit = envelope['limit_amount']
            observed_spend = envelope.get('observed_spend')
            observed_spend_status = envelope.get('observed_spend_status', 'unknown')
            native_limit_verified = bool(envelope.get('native_limit_verified', False))
            policy_revision = envelope['policy_revision']
            safety_margin = envelope['safety_margin']
            spend_age_seconds = envelope.get('spend_age_seconds')
            tolerance_seconds = int(envelope['spend_tolerance_seconds'])
            calculated_at = envelope.get('observed_spend_at') or calculated_at
            reservations = ([{'ref': f'budget:{budget_envelope_ref}:reserved',
                              'amount': envelope['reserved'], 'kind': 'persisted'}]
                            if envelope.get('reserved') not in (None, '0', '0.000000') else [])
            pending_estimates = ([{'ref': f'budget:{budget_envelope_ref}:pending',
                                   'amount': envelope['pending_estimate'], 'kind': 'persisted'}]
                                 if envelope.get('pending_estimate') not in (None, '0', '0.000000') else [])
            budget_context = {'envelope_ref': budget_envelope_ref, 'version': envelope['version'],
                              'monitoring_status': envelope.get('monitoring_status'),
                              'native_limit_verified': native_limit_verified}
        snapshot = build_envelope_snapshot(scope=scope, currency=context.currency, period=period,
                                           limit=limit, observed_spend=observed_spend,
                                           pending_estimates=pending_estimates, reservations=reservations,
                                           safety_margin=safety_margin, calculated_at=calculated_at,
                                           policy_revision=policy_revision,
                                           observed_spend_status=observed_spend_status,
                                           native_limit_verified=native_limit_verified)
        freshness = assess_freshness(snapshot, current_policy_revision=current_policy_revision,
                                     spend_age_seconds=spend_age_seconds,
                                     tolerance_seconds=tolerance_seconds)
        if not native_limit_verified:
            freshness = {**freshness,
                         'reasons': list(dict.fromkeys([*freshness.get('reasons', []),
                                                        'native_limit_unverified'])),
                         'increase_blocked': True,
                         'containment': 'review_policy'}
        return {'snapshot': _serialize_exposure(snapshot), 'freshness': _serialize_exposure(freshness),
                'source': budget_source, 'budget_envelope': budget_context, 'external_mutation': False,
                'formula': snapshot['formula']}

    def ads_exposure_report(self, context: Any, *, report_id: str, currency: str,
                            period: Mapping[str, Any], campaigns: list[Mapping[str, Any]]) -> dict[str, Any]:
        """Aggregate supplied Ads observations inside the authenticated context.

        The report builder deliberately receives the server-derived scope rather than
        trusting a client-provided context object. It performs no external mutation;
        the HTTP boundary records only a redacted audit summary.
        """
        scope = {'operation_id': context.operation_id, 'account_id': context.account_id,
                 'marketplace_id': context.marketplace_id}
        context_currency = getattr(context, 'currency', None)
        if context_currency and str(currency).upper() != str(context_currency).upper():
            raise DomainError('ads_exposure_currency_mismatch',
                              'A moeda do relatório não corresponde ao marketplace autenticado.')
        try:
            result = build_ads_exposure_report(report_id=report_id, context=scope,
                                               currency=currency, period=period,
                                               campaigns=campaigns)
        except AdsExposureReportError as exc:
            raise DomainError('ads_exposure_report_invalid',
                              f'Relatório de exposição inválido: {exc.code}.') from exc
        result['external_mutation'] = False
        return _serialize_exposure(result)

    def ads_exposure_history(self, context: Any, *, limit: int = 50,
                             cursor: str | None = None) -> dict[str, Any]:
        """Return safe, paginated exposure observations for one context."""
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError('invalid_limit', 'O limite deve estar entre 1 e 100.')
        if cursor is not None and (not isinstance(cursor, str) or not cursor.strip()):
            raise DomainError('cursor_invalid', 'Cursor inválido.')
        try:
            page = self._db().list_audit_page(context, limit=limit, cursor=cursor,
                                              object_type='ads_exposure')
        except AttributeError as exc:
            raise DomainError('ads_exposure_history_unavailable',
                              'O histórico de exposição ainda não está disponível neste repositório.') from exc
        items: list[dict[str, Any]] = []
        for event in page.get('items', []):
            if event.get('action') != 'ads:exposure-preview':
                continue
            metadata = event.get('metadata') if isinstance(event.get('metadata'), Mapping) else {}
            items.append({
                'event_id': event.get('id'),
                'occurred_at': event.get('occurred_at'),
                'result': event.get('result'),
                'policy_revision': metadata.get('policy_revision'),
                'increase_blocked': bool(metadata.get('increase_blocked', True)),
                'observed_spend_status': metadata.get('observed_spend_status'),
                'snapshot_status': metadata.get('snapshot_status'),
                'native_limit_verified': bool(metadata.get('native_limit_verified', False)),
                'budget_source': metadata.get('budget_source', 'operator_input'),
                'budget_envelope_ref': metadata.get('budget_envelope_ref'),
                'risk_reasons': [str(reason) for reason in metadata.get('risk_reasons', [])
                                 if isinstance(reason, str)],
                'containment': metadata.get('containment'),
                'spend_age_seconds': metadata.get('spend_age_seconds'),
                'calculated_at': metadata.get('calculated_at'),
            })
        return {'items': items, 'next_cursor': page.get('next_cursor'),
                'coverage': page.get('coverage', 'complete'), 'external_mutation': False}

    def ads_exposure_report_history(self, context: Any, *, limit: int = 50,
                                    cursor: str | None = None) -> dict[str, Any]:
        """Return redacted, paginated aggregate-report audit metadata."""
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError('invalid_limit', 'O limite deve estar entre 1 e 100.')
        if cursor is not None and (not isinstance(cursor, str) or not cursor.strip()):
            raise DomainError('cursor_invalid', 'Cursor inválido.')
        page = self._db().list_audit_page(context, limit=limit, cursor=cursor,
                                          object_type='ads_exposure_report')
        items: list[dict[str, Any]] = []
        for event in page.get('items', []):
            if event.get('action') != 'ads:exposure-report':
                continue
            metadata = event.get('metadata') if isinstance(event.get('metadata'), Mapping) else {}
            period = metadata.get('period') if isinstance(metadata.get('period'), Mapping) else None
            items.append({'event_id': event.get('id'), 'occurred_at': event.get('occurred_at'),
                          'report_id': event.get('object_id'), 'status': event.get('result'),
                          'currency': metadata.get('currency'), 'period': dict(period) if period else None,
                          'campaign_count': metadata.get('campaign_count', 0),
                          'coverage': metadata.get('coverage'), 'external_mutation': False})
        return {'items': items, 'next_cursor': page.get('next_cursor'),
                'coverage': page.get('coverage', 'complete'), 'external_mutation': False}

    def prepare_limited_test(self, context: Any, product_id: str, *, test_id: str, region: str,
                             objective: str, targeting: list[Mapping[str, Any]], budget: Mapping[str, Any],
                             duration: str, stop_rules: list[str], product_evidence_refs: list[str],
                             actor: str, idempotency_key: str | None = None) -> dict[str, Any]:
        """Build a bounded Ads proposal from server-side product/economic facts."""
        product = self.get_product(context, product_id)
        available = {str(item['id']) for item in self._db().list_evidences(context)}
        if any(ref not in available for ref in product_evidence_refs):
            raise DomainError('evidence_scope_denied', 'Aptidão referencia evidência fora do contexto autorizado.')
        readiness = self.offer_readiness(context, product_id, region=region)
        product_readiness = {'status': 'ready' if readiness.get('status') == 'ready' else readiness.get('status'),
                             'evidence_refs': list(product_evidence_refs)}
        records = [e for e in self._db().list_evidences(context)
                   if e['source_type'] == 'operator:economics' and e['metadata'].get('product_id') == product_id]
        economic_model: dict[str, Any] = {'status': 'pending', 'cost_version': '', 'evidence_refs': []}
        if records:
            latest = max(records, key=lambda e: e['collected_at'])
            metadata = latest['metadata']
            model_result = metadata.get('result') or {}
            valid_until = (metadata.get('inputs') or {}).get('valid_until')
            valid = bool(valid_until and str(valid_until) >= datetime.now(timezone.utc).date().isoformat())
            economic_model = {'status': 'ready_for_review' if model_result.get('status') == 'calculated' and valid else 'pending',
                              'cost_version': str(metadata.get('economic_version', '')),
                              'evidence_refs': [str(latest['id'])], 'valid_until': valid_until,
                              'missing_costs': list(model_result.get('missing_costs') or [])}
        observed = product.get('observed') or {}
        inventory = observed.get('inventory') if isinstance(observed.get('inventory'), Mapping) else None
        if inventory is None:
            quantities = [item.get('quantity') for item in observed.get('fulfillmentAvailability', [])
                          if isinstance(item, Mapping) and item.get('quantity') is not None]
            inventory = {'status': 'observed', 'units': sum(quantities)} if quantities else {'status': 'unknown'}
        try:
            result = prepare_limited_test(test_id=test_id, account_id=context.account_id,
                marketplace_id=context.marketplace_id, product_id=product_id,
                product_readiness=product_readiness, economic_model=economic_model,
                inventory=inventory, objective=objective, targeting=targeting, budget=budget,
                duration=duration, stop_rules=stop_rules)
        except LimitedTestError as exc:
            raise DomainError('limited_test_invalid', 'Teste limitado inválido.') from exc
        payload = {**result, 'product_evidence_refs': list(product_evidence_refs),
                   'economic_evidence_refs': economic_model['evidence_refs'], 'prepared_by': actor}
        evidence = self._record(context, 'operator:limited-test', payload,
                                idempotency_key=idempotency_key)
        return {**payload, 'evidence_id': evidence['id']}

    def monitor_limited_test(self, context: Any, *, test_id: str, currency: str,
                             observed_spend: Any, observed_at: str | None, limit: Any,
                             reserved: Any, tolerance_seconds: int, policy_revision: str,
                             current_policy_revision: str, increase: Any,
                             authorization_ref: str | None, metrics: Mapping[str, Any],
                             actor: str, budget_envelope_ref: str | None = None,
                             budget_period_start: str | None = None, budget_period_end: str | None = None,
                             budget_reservation_ref: str | None = None,
                             idempotency_key: str | None = None) -> dict[str, Any]:
        records = [e for e in self._db().list_evidences(context)
                   if e['source_type'] == 'operator:limited-test' and e['metadata'].get('test_id') == test_id]
        if not records:
            raise DomainError('limited_test_not_found', 'Teste limitado não encontrado no contexto autorizado.')
        prepared = max(records, key=lambda e: e['collected_at'])['metadata']
        budget_source = 'operator_input'
        budget_context: dict[str, Any] | None = None
        if budget_reservation_ref is not None and budget_envelope_ref is None:
            raise DomainError('budget_envelope_required', 'Reserva persistida exige envelope de orçamento.')
        if budget_envelope_ref is not None:
            if not budget_period_start or not budget_period_end:
                raise DomainError('budget_period_required', 'Envelope persistido exige período completo.')
            envelope = self.get_budget_envelope(context, envelope_ref=budget_envelope_ref,
                                                period_start=budget_period_start, period_end=budget_period_end,
                                                currency=currency)
            if str(envelope.get('currency', '')).upper() != str(currency).upper():
                raise DomainError('currency_mismatch', 'Envelope e monitoramento precisam usar a mesma moeda.')
            budget_source = 'persisted_envelope'
            limit = envelope['limit_amount']
            reserved = envelope['reserved']
            observed_spend = envelope.get('observed_spend')
            observed_at = envelope.get('observed_spend_at')
            tolerance_seconds = int(envelope['spend_tolerance_seconds'])
            policy_revision = envelope['policy_revision']
            budget_context = {'envelope_ref': budget_envelope_ref, 'version': envelope['version'],
                              'monitoring_status': envelope.get('monitoring_status'),
                              'native_limit_verified': bool(envelope.get('native_limit_verified', False))}
            if budget_reservation_ref is not None:
                reservations = self.list_budget_reservations(
                    context, envelope_ref=budget_envelope_ref, period_start=budget_period_start,
                    period_end=budget_period_end, currency=currency)
                reservation = next((item for item in reservations
                                    if item.get('reservation_ref') == budget_reservation_ref), None)
                if reservation is None:
                    raise DomainError('budget_reservation_not_found', 'Reserva não encontrada no envelope autorizado.')
                budget_context.update({'reservation_ref': budget_reservation_ref,
                                       'reservation_status': reservation.get('status')})
        try:
            monitor = monitor_ads_budget(scope={'operation_id': context.operation_id, 'account_id': context.account_id,
                'marketplace_id': context.marketplace_id}, currency=currency, observed_spend=observed_spend,
                observed_at=observed_at, limit=limit, reserved=reserved, tolerance_seconds=tolerance_seconds,
                policy_revision=policy_revision, current_policy_revision=current_policy_revision,
                native_limit_verified=(budget_context.get('native_limit_verified')
                                       if budget_context is not None else None))
            stop = evaluate_stop_rules(prepared.get('stop_rules', []), metrics=metrics, observed_spend=observed_spend)
            adjustment = assess_ads_adjustment(monitor, increase=increase, authorization_ref=authorization_ref)
        except (AdsMonitoringError, StopRuleError) as exc:
            raise DomainError('ads_monitoring_invalid', 'Monitoramento Ads inválido.') from exc
        if stop['status'] == 'triggered' and adjustment.get('status') != 'blocked':
            adjustment = {"status": "blocked", "reason": "stop_rule_triggered",
                          "triggered": stop['triggered'], "external_mutation": "not_executed"}
        if (budget_context and not budget_context['native_limit_verified']
                and (adjustment.get('status') != 'blocked'
                     or adjustment.get('reason') == 'monitor_guardrail')):
            try:
                increase_value = Decimal(str(increase))
            except (InvalidOperation, TypeError, ValueError):
                increase_value = Decimal('0')
            if increase_value > 0:
                adjustment = {'status': 'blocked', 'reason': 'native_limit_unverified',
                              'external_mutation': 'not_executed'}
        if budget_context and budget_context.get('reservation_ref') and budget_context.get('reservation_status') not in {'reserved', 'unknown'}:
            try:
                increase_value = Decimal(str(increase))
            except (InvalidOperation, TypeError, ValueError):
                increase_value = Decimal('0')
            if increase_value > 0:
                adjustment = {'status': 'blocked', 'reason': 'reservation_unavailable',
                              'reservation_status': budget_context.get('reservation_status'),
                              'external_mutation': 'not_executed'}
        payload = {'test_id': test_id, 'monitor': _serialize_exposure(monitor),
                   'stop_evaluation': _serialize_exposure(stop), 'adjustment': _serialize_exposure(adjustment),
                   'prepared_status': prepared.get('status'), 'observed_by': actor,
                   'budget_source': budget_source, 'budget_envelope': budget_context,
                   'external_mutation': False}
        evidence = self._record(context, 'operator:ads-monitoring', payload,
                                idempotency_key=idempotency_key)
        return {**payload, 'evidence_id': evidence['id']}

    def update_ads_campaign_budget(self, context: Any, *, campaign_id: str,
                                   current_budget: Any, daily_budget: Any, currency: str,
                                   observed_spend: Any, observed_at: str | None,
                                   limit: Any, reserved: Any, tolerance_seconds: int,
                                   policy_revision: str, current_policy_revision: str,
                                   authorization_ref: str, native_limit_verified: bool,
                                   execute_external: bool, actor: str,
                                   idempotency_key: str | None = None) -> dict[str, Any]:
        """Prepare or execute one guarded Ads budget change."""
        try:
            before = Decimal(str(current_budget))
            after = Decimal(str(daily_budget))
            if not before.is_finite() or before <= 0 or not after.is_finite() or after <= 0:
                raise ValueError
            delta = after - before
            monitor = monitor_ads_budget(
                scope={'operation_id': context.operation_id, 'account_id': context.account_id,
                       'marketplace_id': context.marketplace_id},
                currency=currency, observed_spend=observed_spend, observed_at=observed_at,
                limit=limit, reserved=reserved, tolerance_seconds=tolerance_seconds,
                policy_revision=policy_revision, current_policy_revision=current_policy_revision,
                native_limit_verified=native_limit_verified,
            )
            adjustment = assess_ads_adjustment(
                monitor, increase=max(delta, Decimal('0')), authorization_ref=authorization_ref,
            )
        except (ValueError, InvalidOperation, AdsMonitoringError) as exc:
            raise DomainError('ads_budget_update_invalid', 'Parâmetros de orçamento Ads inválidos.') from exc
        if delta <= 0 and adjustment.get('status') in {'blocked', 'pending'}:
            adjustment = {'status': 'eligible_for_review', 'increase': Decimal('0'),
                          'authorization_ref': authorization_ref,
                          'external_mutation': 'not_executed'}
        payload = {'campaign_id': campaign_id, 'before_budget': before, 'daily_budget': after,
                   'currency': currency.upper(), 'monitor': _serialize_exposure(monitor),
                   'adjustment': _serialize_exposure(adjustment), 'authorization_ref': authorization_ref,
                   'executed_by': actor, 'external_mutation': False}
        if adjustment.get('status') != 'eligible_for_review':
            return {**payload, 'status': adjustment.get('status', 'blocked'), 'evidence_id': None}
        key = idempotency_key or f'ads-budget:{campaign_id}:{after}:{policy_revision}'
        existing = next((e for e in self._db().list_evidences(context)
                         if e.get('source_type') == 'operator:ads-budget-update'
                         and (e.get('metadata') or {}).get('idempotency_key') == key), None)
        if existing:
            return {**(existing.get('metadata') or {}), 'status': 'deduplicated',
                    'evidence_id': existing.get('id'), 'external_mutation': bool((existing.get('metadata') or {}).get('external_mutation'))}
        if execute_external:
            result = AmazonAdsApiClient(SecretVaultProvider()).update_campaign_budget(
                campaign_id=campaign_id, daily_budget=after, authorization_ref=authorization_ref,
            )
            if result.get('status') != 'submitted':
                payload.update({'status': 'blocked', 'provider': result, 'external_mutation': False})
            else:
                payload.update({'status': 'awaiting_confirmation', 'provider': result,
                                'external_mutation': True, 'next_action': 'read_campaign_and_reconcile'})
        else:
            payload.update({'status': 'eligible_for_review', 'external_mutation': False})
        evidence = self._record(context, 'operator:ads-budget-update',
                                {**payload, 'idempotency_key': key}, idempotency_key=key)
        return {**payload, 'evidence_id': evidence['id']}

    def evaluate_limited_test(self, context: Any, *, test_id: str, version: str,
                              design: str, minimum_samples: int, sample_count: int,
                              evidence_refs: list[str], observed_effect: str | None,
                              decision_rules: list[Mapping[str, Any]], deviation: bool,
                              actor: str, baseline_evidence_ref: str | None = None,
                              cost_evidence_refs: list[str] | None = None,
                              idempotency_key: str | None = None) -> dict[str, Any]:
        records = [e for e in self._db().list_evidences(context)
                   if e['source_type'] == 'operator:limited-test' and e['metadata'].get('test_id') == test_id]
        if not records:
            raise DomainError('limited_test_not_found', 'Teste limitado não encontrado no contexto autorizado.')
        available = {str(item['id']) for item in self._db().list_evidences(context)}
        cost_refs = list(dict.fromkeys(str(ref) for ref in (cost_evidence_refs or []) if str(ref).strip()))
        baseline_ref = str(baseline_evidence_ref).strip() if baseline_evidence_ref else None
        all_refs = list(dict.fromkeys([*evidence_refs, *( [baseline_ref] if baseline_ref else []), *cost_refs]))
        if any(ref not in available for ref in all_refs):
            raise DomainError('evidence_scope_denied', 'A avaliação referencia evidência fora do contexto autorizado.')
        experiment = {'experiment_id': test_id, 'version': version, 'design': design,
                      'decision_rules': [dict(rule) for rule in decision_rules],
                      'minimum_samples': minimum_samples}
        try:
            evaluation = evaluate_experiment(experiment, sample_count=sample_count,
                evidence_refs=all_refs, observed_effect=observed_effect, deviation=deviation)
        except ExperimentError as exc:
            raise DomainError('experiment_evaluation_invalid', 'Avaliação do teste inválida.') from exc
        payload = {**evaluation, 'test_id': test_id, 'baseline_evidence_ref': baseline_ref,
                   'baseline_linked': bool(baseline_ref), 'cost_evidence_refs': cost_refs,
                   'costs_linked': bool(cost_refs), 'reviewed_by': actor, 'external_mutation': False}
        evidence = self._record(context, 'operator:ads-evaluation', payload,
                                idempotency_key=idempotency_key)
        return {**payload, 'evidence_id': evidence['id']}

    def limited_test_history(self, context: Any, test_id: str, *, limit: int = 50,
                             cursor: int = 0) -> dict[str, Any]:
        """Return a safe phase timeline for one context-bound Ads test."""
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError('invalid_limit', 'O limite deve estar entre 1 e 100.')
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError('cursor_invalid', 'Cursor inválido.')
        repository = self._db()
        page_lookup = getattr(repository, 'list_evidences_metadata_page', None)
        page_result = (page_lookup(context,
                                    source_types=('operator:limited-test', 'operator:ads-monitoring', 'operator:ads-evaluation'),
                                    metadata_key='test_id', metadata_value=test_id,
                                    limit=limit, cursor=cursor)
                       if callable(page_lookup) else None)
        if page_result is not None:
            records = page_result['items']
            total = page_result['total']
            next_cursor = page_result['next_cursor']
        else:
            records = [e for e in repository.list_evidences(context)
                       if e['source_type'] in {'operator:limited-test', 'operator:ads-monitoring', 'operator:ads-evaluation'}
                       and isinstance(e.get('metadata'), Mapping)
                       and e['metadata'].get('test_id') == test_id]
            records.sort(key=lambda item: (item['collected_at'], item['id']))
            total = len(records)
            page = records[cursor:cursor + limit]
            next_cursor = cursor + len(page) if cursor + len(page) < total else None
            records = page
        if not records and cursor == 0:
            raise DomainError('limited_test_not_found', 'Teste limitado não encontrado no contexto autorizado.')
        items: list[dict[str, Any]] = []
        for evidence in records:
            metadata = evidence['metadata']
            adjustment = metadata.get('adjustment') if isinstance(metadata.get('adjustment'), Mapping) else {}
            stop = metadata.get('stop_evaluation') if isinstance(metadata.get('stop_evaluation'), Mapping) else {}
            monitor = metadata.get('monitor') if isinstance(metadata.get('monitor'), Mapping) else {}
            budget = metadata.get('budget_envelope') if isinstance(metadata.get('budget_envelope'), Mapping) else {}
            cost_refs = metadata.get('cost_evidence_refs') if isinstance(metadata.get('cost_evidence_refs'), list) else []
            items.append({'evidence_id': evidence['id'], 'source_type': evidence['source_type'],
                          'collected_at': evidence['collected_at'],
                          'status': metadata.get('status') or adjustment.get('status') or stop.get('status'),
                          'version': metadata.get('version') or metadata.get('test_version'),
                          'stop_status': stop.get('status'),
                          'stop_triggered': [str(rule) for rule in stop.get('triggered', [])
                                             if isinstance(rule, str)],
                          'stop_missing_data': [str(item) for item in stop.get('missing_data', [])
                                                if isinstance(item, str)],
                          'monitor_status': monitor.get('status'),
                          'monitor_policy_revision': monitor.get('policy_revision'),
                          'monitor_risk_reasons': [str(reason) for reason in monitor.get('reasons', [])
                                                   if isinstance(reason, str)],
                          'increase_blocked': monitor.get('increase_blocked'),
                          'containment': monitor.get('containment'),
                          'budget_source': metadata.get('budget_source'),
                          'budget_envelope_ref': budget.get('envelope_ref'),
                          'native_limit_verified': budget.get('native_limit_verified'),
                          'baseline_linked': bool(metadata.get('baseline_linked', False)),
                          'costs_linked': bool(metadata.get('costs_linked', False)),
                          'cost_evidence_count': len(cost_refs),
                          'evaluation_result': metadata.get('result'),
                          'evaluation_decision': metadata.get('decision'),
                          'evaluation_missing_data': [str(item) for item in metadata.get('missing_data', [])
                                                      if isinstance(item, str)],
                          'causal_claim': bool(metadata.get('causal_claim', False))})
        if page_result is None:
            items.sort(key=lambda item: (item['collected_at'], item['evidence_id']))
        return {'test_id': test_id, 'items': items, 'total': total, 'next_cursor': next_cursor,
                'external_mutation': 'not_executed'}

    def custom_readiness(self, context: Any, product_id: str, *, personalization_need: bool,
                         regional_availability: str, product_suitability: str,
                         eligibility: Mapping[str, Any], alternatives: list[str]) -> dict[str, Any]:
        """Assess Custom locally; the endpoint never enrolls an account or product."""
        self.get_product(context, product_id)
        evidence_refs = eligibility.get('evidence_refs', []) if isinstance(eligibility, Mapping) else []
        available_evidence = {str(item['id']) for item in self._db().list_evidences(context)}
        if isinstance(evidence_refs, list) and any(str(ref) not in available_evidence for ref in evidence_refs):
            raise DomainError('evidence_scope_denied', 'A prontidão Custom referencia evidência fora do contexto autorizado.')
        facts = {'product_id': product_id, 'account_id': context.account_id,
                 'marketplace_id': context.marketplace_id,
                 'personalization_need': personalization_need,
                 'regional_availability': regional_availability,
                 'product_suitability': product_suitability,
                 'eligibility': dict(eligibility), 'alternatives': list(alternatives)}
        try:
            result = assess_custom(facts)
        except CustomReadinessError as exc:
            raise DomainError('custom_readiness_invalid', 'A avaliação Custom não atende ao contrato local.') from exc
        evidence = self._record(context, 'operator:custom-readiness', result)
        return {**result, 'evidence_id': evidence['id']}

    def custom_readiness_history(self, context: Any, product_id: str, *,
                                 limit: int = 50, cursor: int = 0) -> dict[str, Any]:
        """Return a redacted, context-bound timeline of readiness assessments."""
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError('invalid_limit', 'O limite deve estar entre 1 e 100.')
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError('cursor_invalid', 'Cursor inválido.')
        self.get_product(context, product_id)
        repository = self._db()
        page_lookup = getattr(repository, 'list_evidences_metadata_page', None)
        page_result = (page_lookup(context, source_types=('operator:custom-readiness',),
                                    metadata_key='product_id', metadata_value=product_id,
                                    limit=limit, cursor=cursor, status='active')
                       if callable(page_lookup) else None)
        records = page_result['items'] if page_result is not None else [e for e in repository.list_evidences(context)
                   if e.get('source_type') == 'operator:custom-readiness'
                   and e.get('status', 'active') == 'active'
                   and isinstance(e.get('metadata'), Mapping)
                   and e.get('metadata', {}).get('product_id') == product_id]
        items: list[dict[str, Any]] = []
        for evidence in records:
            metadata = evidence['metadata']
            if page_result is None and metadata.get('product_id') != product_id:
                continue
            eligibility = metadata.get('eligibility')
            eligibility_view = eligibility if isinstance(eligibility, Mapping) else {}
            refs = eligibility_view.get('evidence_refs', [])
            rules = eligibility_view.get('rule_refs', [])
            items.append({
                'evidence_id': evidence['id'],
                'source_type': evidence['source_type'],
                'collected_at': evidence['collected_at'],
                'status': metadata.get('status'),
                'reason': metadata.get('reason'),
                'missing_data': list(metadata.get('missing_data', [])) if isinstance(metadata.get('missing_data'), list) else [],
                'eligibility_status': eligibility_view.get('status'),
                'evidence_refs': list(refs) if isinstance(refs, list) else [],
                'rule_refs': list(rules) if isinstance(rules, list) else [],
            })
        if not items:
            raise DomainError('custom_readiness_not_found', 'Nenhuma avaliação Custom encontrada no contexto autorizado.')
        if page_result is None:
            items.sort(key=lambda item: (item['collected_at'], item['evidence_id']))
            total = len(items)
            page = items[cursor:cursor + limit]
            next_cursor = cursor + len(page) if cursor + len(page) < total else None
        else:
            total = page_result['total']
            next_cursor = page_result['next_cursor']
            page = items
        return {'product_id': product_id, 'items': page, 'total': total, 'next_cursor': next_cursor,
                'external_mutation': 'not_executed'}

    def prepare_custom_proposal(self, context: Any, product_id: str, *, proposal_id: str,
                                model_version: str, options: list[Mapping[str, Any]],
                                pricing_rules: list[Mapping[str, Any]], production_handoff: str,
                                captured: Mapping[str, Any], production: Mapping[str, Any],
                                costs_validated: bool, logistics_validated: bool,
                                cost_evidence_refs: list[str], logistics_evidence_refs: list[str],
                                rule_version: str | None, actor: str,
                                idempotency_key: str | None = None) -> dict[str, Any]:
        """Prepare a versioned Custom proposal and persist its review dossier only."""
        self.get_product(context, product_id)
        available_evidence = {str(item['id']) for item in self._db().list_evidences(context)}
        if costs_validated is True and not cost_evidence_refs:
            raise DomainError('custom_validation_evidence_required', 'Custos validados exigem evidência contextual.')
        if logistics_validated is True and not logistics_evidence_refs:
            raise DomainError('custom_validation_evidence_required', 'Logística validada exige evidência contextual.')
        referenced = set(cost_evidence_refs) | set(logistics_evidence_refs)
        if not referenced.issubset(available_evidence):
            raise DomainError('evidence_scope_denied', 'A validação Custom referencia evidência fora do contexto autorizado.')
        try:
            model = build_custom_model(options, pricing_rules=pricing_rules,
                                       production_handoff=production_handoff)
            flow = assess_custom_flow(model=model, captured=captured, production=production,
                                      costs_validated=costs_validated,
                                      logistics_validated=logistics_validated,
                                      rule_version=rule_version)
            proposal = create_custom_proposal(
                proposal_id=proposal_id,
                context={'operation_id': context.operation_id, 'account_id': context.account_id,
                         'marketplace_id': context.marketplace_id, 'product_id': product_id},
                flow_result=flow, model_version=model_version)
        except (CustomReadinessError, CustomFlowError, CustomProposalError) as exc:
            raise DomainError('custom_proposal_invalid', 'A proposta Custom não pode ser preparada.') from exc
        payload = {'proposal': proposal, 'model': model, 'flow': flow, 'prepared_by': actor,
                   'cost_evidence_refs': list(cost_evidence_refs),
                   'logistics_evidence_refs': list(logistics_evidence_refs),
                   'external_mutation': 'not_executed'}
        evidence = self._record(context, 'operator:custom-proposal', payload,
                                idempotency_key=idempotency_key)
        return {**proposal, 'model': model, 'flow': flow, 'evidence_id': evidence['id'],
                'external_mutation': 'not_executed'}

    def _latest_custom_proposal(self, context: Any, proposal_id: str) -> dict[str, Any]:
        records = [e for e in self._db().list_evidences(context)
                   if e['source_type'] in {'operator:custom-proposal', 'operator:custom-proposal-revision',
                                           'operator:custom-proposal-approval'}
                   and isinstance(e.get('metadata'), Mapping)
                   and isinstance(e['metadata'].get('proposal'), Mapping)
                   and e['metadata']['proposal'].get('proposal_id') == proposal_id]
        if not records:
            raise DomainError('custom_proposal_not_found', 'Proposta Custom não encontrada no contexto autorizado.')
        return dict(max(records, key=lambda e: (e['collected_at'], e['id']))['metadata']['proposal'])

    def _custom_approval_replay(self, context: Any, proposal_id: str, *, expected_revision: int,
                                actor: str, authorization_ref: str,
                                idempotency_key: str | None) -> dict[str, Any] | None:
        """Return a prior approval only for an exact, context-bound command replay."""
        if not idempotency_key:
            return None
        repository = self._db()
        lookup = getattr(repository, 'get_evidence_by_idempotency', None)
        candidates = ([lookup(context, source_type='operator:custom-proposal-approval',
                               idempotency_key=idempotency_key)] if callable(lookup) else
                      [e for e in repository.list_evidences(context)
                       if e.get('source_type') == 'operator:custom-proposal-approval'
                       and e.get('idempotency_key') == idempotency_key])
        for evidence in candidates:
            if not evidence:
                continue
            if (evidence.get('source_type') != 'operator:custom-proposal-approval'
                    or not isinstance(evidence.get('metadata'), Mapping)):
                continue
            metadata = evidence['metadata']
            prior = metadata.get('proposal')
            if not isinstance(prior, Mapping) or prior.get('proposal_id') != proposal_id:
                raise DomainError('idempotency_conflict', 'A chave de aprovação já pertence a outra proposta.')
            if (metadata.get('approved_by') != actor
                    or metadata.get('authorization_ref') != authorization_ref
                    or prior.get('revision') != expected_revision + 1):
                raise DomainError('idempotency_conflict', 'A chave de aprovação foi reutilizada com parâmetros diferentes.')
            return {**dict(prior), 'evidence_id': evidence['id'], 'external_mutation': 'not_executed'}
        return None

    def approve_custom_proposal(self, context: Any, proposal_id: str, *, expected_revision: int,
                                actor: str, authorization_ref: str,
                                idempotency_key: str | None = None) -> dict[str, Any]:
        replay = self._custom_approval_replay(context, proposal_id, expected_revision=expected_revision,
                                              actor=actor, authorization_ref=authorization_ref,
                                              idempotency_key=idempotency_key)
        if replay is not None:
            return replay
        proposal = self._latest_custom_proposal(context, proposal_id)
        try:
            approved = approve_custom_proposal(proposal, expected_revision=expected_revision,
                                               actor_id=actor, authorization_ref=authorization_ref)
        except CustomProposalError as exc:
            raise DomainError('custom_proposal_approval_invalid', 'A aprovação Custom não pode ser registrada.') from exc
        payload = {'proposal': approved, 'approved_by': actor,
                   'authorization_ref': authorization_ref, 'external_mutation': 'not_executed'}
        evidence = self._record(context, 'operator:custom-proposal-approval', payload,
                                idempotency_key=idempotency_key)
        return {**approved, 'evidence_id': evidence['id'], 'external_mutation': 'not_executed'}

    def revise_custom_proposal(self, context: Any, proposal_id: str, *, expected_revision: int,
                               production_spec: Mapping[str, Any] | None, rule_version: str | None,
                               actor: str, idempotency_key: str | None = None) -> dict[str, Any]:
        proposal = self._latest_custom_proposal(context, proposal_id)
        try:
            revised = revise_custom_proposal(proposal, expected_revision=expected_revision,
                                             production_spec=production_spec, rule_version=rule_version)
        except CustomProposalError as exc:
            raise DomainError('custom_proposal_revision_invalid', 'A revisão Custom não pode ser registrada.') from exc
        payload = {'proposal': revised, 'revised_by': actor, 'external_mutation': 'not_executed'}
        evidence = self._record(context, 'operator:custom-proposal-revision', payload,
                                idempotency_key=idempotency_key)
        return {**revised, 'evidence_id': evidence['id'], 'external_mutation': 'not_executed'}

    def custom_activation_check(self, context: Any, proposal_id: str, *, actor: str,
                                authorization_ref: str, correlation_id: str,
                                current_model_version: str, current_rule_version: str | None) -> dict[str, Any]:
        proposal = self._latest_custom_proposal(context, proposal_id)
        product_id = proposal.get('product_id')
        if not isinstance(product_id, str) or not self._db().get_product(context, product_id):
            raise DomainError('custom_context_mismatch', 'Produto da proposta não pertence ao contexto autorizado.')
        prior = [e for e in self._db().list_evidences(context)
                 if e['source_type'] == 'operator:custom-activation-check'
                 and isinstance(e.get('metadata'), Mapping)
                 and e['metadata'].get('correlation_id') == correlation_id]
        if prior:
            previous = max(prior, key=lambda e: (e['collected_at'], e['id']))
            previous_result = previous['metadata']
            same_request = all(previous_result.get(key) == value for key, value in {
                'proposal_id': proposal_id, 'revision': proposal.get('revision'),
                'authorization_ref': authorization_ref,
                'current_model_version': current_model_version,
                'current_rule_version': current_rule_version}.items())
            if same_request:
                return {**previous_result, 'evidence_id': previous['id']}
            raise DomainError('custom_activation_correlation_conflict',
                              'A correlação de ativação já foi usada por outra solicitação.')
        try:
            result = prepare_custom_activation(
                proposal, context={'account_id': context.account_id,
                                   'marketplace_id': context.marketplace_id,
                                   'product_id': product_id},
                actor_id=actor, authorization_ref=authorization_ref,
                correlation_id=correlation_id, current_model_version=current_model_version,
                current_rule_version=current_rule_version)
        except CustomProposalError as exc:
            raise DomainError('custom_activation_invalid', 'A ativação Custom não pode ser preparada.') from exc
        result['correlation_id'] = correlation_id
        result['current_model_version'] = current_model_version
        result['current_rule_version'] = current_rule_version
        evidence = self._record(context, 'operator:custom-activation-check', result)
        return {**result, 'evidence_id': evidence['id']}

    def custom_proposal_history(self, context: Any, product_id: str, proposal_id: str, *,
                                limit: int = 50, cursor: int = 0) -> dict[str, Any]:
        """Return a safe, context-bound timeline without exposing raw model payloads."""
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError('invalid_limit', 'O limite deve estar entre 1 e 100.')
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError('cursor_invalid', 'Cursor inválido.')
        self.get_product(context, product_id)
        repository = self._db()
        page_lookup = getattr(repository, 'list_custom_proposal_evidences_page', None)
        page_result = (page_lookup(context, proposal_id=proposal_id, limit=limit, cursor=cursor)
                       if callable(page_lookup) else None)
        records = page_result['items'] if page_result is not None else [e for e in repository.list_evidences(context)
                   if e['source_type'] in {'operator:custom-proposal', 'operator:custom-proposal-revision',
                                           'operator:custom-proposal-approval', 'operator:custom-activation-check'}
                   and isinstance(e.get('metadata'), Mapping)]
        items: list[dict[str, Any]] = []
        for evidence in records:
            metadata = evidence['metadata']
            proposal = metadata.get('proposal') if isinstance(metadata.get('proposal'), Mapping) else metadata
            if not isinstance(proposal, Mapping) or proposal.get('proposal_id') != proposal_id:
                continue
            if proposal.get('product_id') not in (None, product_id):
                raise DomainError('custom_context_mismatch', 'A proposta não pertence ao produto consultado.')
            items.append({'evidence_id': evidence['id'], 'source_type': evidence['source_type'],
                          'collected_at': evidence['collected_at'],
                          'status': proposal.get('status'), 'revision': proposal.get('revision'),
                          'reason': metadata.get('reason'), 'correlation_id': metadata.get('correlation_id')})
        if not items:
            raise DomainError('custom_proposal_not_found', 'Proposta Custom não encontrada no contexto autorizado.')
        if page_result is None:
            items.sort(key=lambda item: (item['collected_at'], item['evidence_id']))
            total = len(items)
            page = items[cursor:cursor + limit]
            next_cursor = cursor + len(page) if cursor + len(page) < total else None
        else:
            total = page_result['total']
            next_cursor = page_result['next_cursor']
            page = items
        return {'proposal_id': proposal_id, 'product_id': product_id, 'items': page,
                'total': total, 'next_cursor': next_cursor,
                'external_mutation': 'not_executed'}

    def get_budget_envelope(self, context: Any, *, envelope_ref: str, period_start: str,
                            period_end: str, currency: str) -> dict[str, Any]:
        result = self._db().get_budget_envelope(context, envelope_ref=envelope_ref,
                                                 period_start=period_start, period_end=period_end,
                                                 currency=currency)
        if not result:
            raise DomainError('budget_envelope_not_found', 'Envelope de orçamento não encontrado.')
        return result

    def list_budget_reservations(self, context: Any, *, envelope_ref: str, period_start: str,
                                 period_end: str, currency: str) -> list[dict[str, Any]]:
        return self._db().list_budget_reservations(context, envelope_ref=envelope_ref,
                                                   period_start=period_start, period_end=period_end,
                                                   currency=currency)

    def reserve_budget(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        result = self._db().reserve_budget(context, **kwargs)
        result['external_mutation'] = False
        return result

    def reconcile_budget_reservation(self, context: Any, reservation_id: str, **kwargs: Any) -> dict[str, Any]:
        result = self._db().reconcile_budget_reservation(context, reservation_id, **kwargs)
        result['external_mutation'] = False
        return result
    def link_budget_economic_model(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        return self._db().link_budget_economic_model(context, **kwargs)
    def update_budget_observation(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        return self._db().update_budget_observation(context, **kwargs)
    def record_usage(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        return self._db().record_usage(context, **kwargs)
    def list_usage(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        return self._db().list_usage(context, **kwargs)
    def get_product(self, context: Any, product_id: str) -> dict[str, Any]:
        row = self._db().get_product(context, product_id)
        if not row: raise DomainError("product_not_found", "Produto não encontrado no contexto atual.")
        return row

    def get_product_dossier(self, context: Any, product_id: str) -> dict[str, Any]:
        product = self.get_product(context, product_id)
        snapshot = self._db().dashboard_snapshot(context)
        audits = self._db().list_audit(context)
        executions = self._db().list_executions(context)
        evidences = snapshot["evidences"]
        cases_all = snapshot["cases"]
        tasks_all = snapshot["tasks"]
        proposals = [p for p in snapshot["proposals"] if p.get("offer_ref") == product_id]
        proposal_ids = {p["id"] for p in proposals}

        # Relate cases via evidences mentioning this product_id or proposals pointing to it.
        related_case_ids: set[str] = {p["case_id"] for p in proposals if p.get("case_id")}
        for ev in evidences:
            meta = ev.get("metadata") or {}
            if meta.get("product_id") == product_id or ev.get("source_type") == f"diagnostic:{product_id}":
                if meta.get("case_id"):
                    related_case_ids.add(str(meta["case_id"]))

        related_cases: list[dict[str, Any]] = []
        for case in cases_all:
            if case["id"] in related_case_ids:
                case_tasks = [t for t in tasks_all if t.get("case_id") == case["id"]]
                active_task = next((t for t in case_tasks if t.get("status") != "completed"), case_tasks[0] if case_tasks else None)
                case_refs = [ev["id"] for ev in evidences if (ev.get("metadata") or {}).get("case_id") == case["id"]]
                related_cases.append({
                    "case_id": case["id"],
                    "status": case["status"],
                    "owner": active_task["assignee"] if active_task else "orchestrator",
                    "next_action": active_task["title"] if active_task else (case.get("hypothesis") or "Revisar diagnóstico"),
                    "evidence_refs": case_refs,
                    "context": {
                        "operation_id": context.operation_id,
                        "account_id": context.account_id,
                        "marketplace_id": context.marketplace_id,
                    },
                })

        active_tasks = [t for t in tasks_all if t.get("case_id") in related_case_ids and t.get("status") != "completed"]
        first_task = active_tasks[0] if active_tasks else next((t for t in tasks_all if t.get("case_id") in related_case_ids), None)
        plan = ({"owner": first_task["assignee"], "next_action": first_task["title"], "status": first_task["status"]}
                if first_task else None)

        history: list[dict[str, Any]] = []
        for event in audits:
            meta = event.get("metadata") or {}
            if event.get("object_id") == product_id or meta.get("product_id") == product_id:
                history.append({
                    "event_id": event["id"],
                    "kind": f"audit:{event['action']}",
                    "occurred_at": event.get("occurred_at"),
                    "actor": event.get("actor_id"),
                    "status": event.get("result"),
                    "evidence_refs": [ref for ref in (meta.get("evidence_refs") or []) if isinstance(ref, str) and ref.strip()],
                })
        for exc in executions:
            if exc.get("proposal_id") in proposal_ids:
                history.append({
                    "event_id": exc["id"],
                    "kind": f"execution:{exc['mode']}",
                    "occurred_at": exc.get("updated_at") or exc.get("created_at"),
                    "actor": "assisted_operator",
                    "status": exc.get("status"),
                    "evidence_refs": [],
                })

        observed = product.get("observed") or {}
        offers: list[dict[str, Any]] = []
        if product.get("sku") or product.get("asin"):
            offers.append({
                "offer_id": product.get("sku") or product_id,
                "asin": product.get("asin"),
                "sku": product.get("sku"),
                "account_id": context.account_id,
                "marketplace_id": context.marketplace_id,
                "state": "observed" if observed else "declared",
            })

        facts: list[dict[str, Any]] = []
        for key, value in (product.get("attributes") or {}).items():
            facts.append({"attribute": str(key), "value": value, "origin": "product_attributes", "status": "declared", "evidence_refs": []})
        if observed.get("summaries"):
            statuses = sorted({s for item in observed["summaries"] for s in item.get("status", [])})
            amazon_ev = next((ev["id"] for ev in evidences if ev.get("source_type") == "amazon:listings-items"), None)
            if amazon_ev:
                facts.append({"attribute": "amazon_listing_status", "value": statuses, "origin": "amazon_sp_api",
                              "status": "observed", "evidence_refs": [amazon_ev]})

        reports = [ev for ev in evidences if ev.get("source_type") == "manual:business_report"]
        sku_rows = [r for rep in reports for r in (rep.get("metadata") or {}).get("rows", []) if product.get("sku") and r.get("sku") == product.get("sku")]
        econ = [ev for ev in evidences if ev.get("source_type") == "operator:economics" and (ev.get("metadata") or {}).get("product_id") == product_id]
        custom_ev = [
            ev for ev in evidences
            if str(ev.get("source_type", "")).startswith("operator:custom_")
            and ((ev.get("metadata") or {}).get("product_id") == product_id or (ev.get("metadata") or {}).get("sku") == product.get("sku"))
        ]
        logistics_ev = [
            ev for ev in evidences
            if str(ev.get("source_type", "")) in {"operator:offer_readiness", "operator:logistics"}
            and ((ev.get("metadata") or {}).get("product_id") == product_id or (ev.get("metadata") or {}).get("sku") == product.get("sku"))
        ]
        ads_tests = [
            item for item in (self._db().list_ads_limited_tests(context) if hasattr(self._db(), "list_ads_limited_tests") else [])
            if item.get("product_id") == product_id or item.get("sku") == product.get("sku")
        ]
        ads_reports = [
            item for item in (self._db().list_ads_exposure_reports(context) if hasattr(self._db(), "list_ads_exposure_reports") else [])
            if item.get("product_id") == product_id or item.get("sku") == product.get("sku")
        ]
        budgets = self._db().list_budgets(context) if hasattr(self._db(), "list_budgets") else []
        modules = {
            "listing": {"state": "available", "metrics": {"proposals": len(proposals), "has_observed_snapshot": bool(observed)}} if (observed or proposals) else {"state": "waiting_data", "explanation": "listing_snapshot_or_draft_pending"},
            "discovery": {"state": "available", "metrics": {"report_rows": len(sku_rows)}} if sku_rows else {"state": "waiting_data", "explanation": "business_report_for_sku_pending"},
            "economics": {"state": "available", "metrics": {"revisions": len(econ)}} if econ else {"state": "waiting_data", "explanation": "cost_model_not_declared"},
            "cases": {"state": "available", "metrics": {"count": len(related_cases)}} if related_cases else {"state": "waiting_data", "explanation": "no_cases_linked_to_product"},
            "history": {"state": "available", "metrics": {"events": len(history)}} if history else {"state": "waiting_data", "explanation": "no_history_events_recorded"},
            "custom": {"state": "available", "metrics": {"records": len(custom_ev)}} if custom_ev else {"state": "waiting_data", "explanation": "custom_readiness_or_proposal_pending"},
            "logistics": {"state": "available", "metrics": {"assessments": len(logistics_ev)}} if logistics_ev else {"state": "waiting_data", "explanation": "offer_readiness_or_logistics_pending"},
            "ads": {"state": "available", "metrics": {"tests": len(ads_tests), "reports": len(ads_reports), "budgets": len(budgets)}} if (ads_tests or ads_reports) else {"state": "waiting_data", "explanation": "ads_limited_test_or_exposure_pending"},
        }
        try:
            dossier = build_product_dossier(
                {**product, "offers": offers, "facts": facts or None,
                 "context": {"operation_id": context.operation_id, "account_id": context.account_id, "marketplace_id": context.marketplace_id}},
                context={"operation_id": context.operation_id, "account_id": context.account_id, "marketplace_id": context.marketplace_id},
                plan=plan,
                history=history or None,
                modules=modules,
                cases=related_cases or None,
                access_allowed=True,
            )
        except ProductDossierError as exc:
            raise DomainError(exc.code, f"Dossiê inválido: {exc.code}") from exc
        return {**dossier, "product": product}

    def _onboarding_context(self, context: Any) -> dict[str, str]:
        return {"operation_id": context.operation_id, "account_id": context.account_id, "marketplace_id": context.marketplace_id}

    def _load_or_init_onboarding(self, context: Any) -> tuple[dict[str, Any], bool]:
        row = self._db().get_onboarding_session(context)
        if row:
            return dict(row["state"]), True
        return create_onboarding_session(session_id="default", context=self._onboarding_context(context)), False

    def _onboarding_payload(self, context: Any, session: Mapping[str, Any], *, persisted: bool,
                            prepared: Mapping[str, Any] | None = None) -> dict[str, Any]:
        questions = next_onboarding_questions(session)
        return {
            "session": dict(session),
            "questions": questions,
            "persisted": persisted,
            "available_products": self.list_products(context),
            **({"prepared_diagnostic": dict(prepared)} if prepared is not None else {}),
        }

    def _persist_onboarding(self, context: Any, updated: Mapping[str, Any], *, persisted: bool,
                            expected_revision: int, actor_id: str, action: str,
                            prepared: Mapping[str, Any] | None = None) -> dict[str, Any]:
        stored_expected = expected_revision if persisted else None
        saved = self._db().save_onboarding_session(context, state=updated, expected_revision=stored_expected, actor_id=actor_id)
        self._db().append_audit(
            context, actor_id=actor_id, actor_type="human", action=action,
            object_type="onboarding_session", object_id="default", result=saved["status"],
            metadata={"revision": saved["revision"], "missing_data": updated.get("missing_data", [])},
        )
        return self._onboarding_payload(context, saved["state"], persisted=True, prepared=prepared)

    def get_onboarding(self, context: Any) -> dict[str, Any]:
        session, persisted = self._load_or_init_onboarding(context)
        return self._onboarding_payload(context, session, persisted=persisted)

    def save_onboarding_answer(self, context: Any, *, field: str, value: Any, source_type: str,
                               source_ref: str, expected_revision: int, actor_id: str) -> dict[str, Any]:
        session, persisted = self._load_or_init_onboarding(context)
        try:
            updated = _flow_save_answer(session, field=field, value=value, source_type=source_type,
                                        source_ref=source_ref, expected_revision=expected_revision)
        except OnboardingError as exc:
            if exc.code == "session_revision_conflict":
                raise ConflictError("A sessão de onboarding mudou no servidor; atualize antes de continuar.") from exc
            raise DomainError(exc.code, f"Resposta de onboarding inválida: {exc.code}") from exc
        return self._persist_onboarding(context, updated, persisted=persisted, expected_revision=expected_revision,
                                        actor_id=actor_id, action="onboarding:answer")

    def add_onboarding_product(self, context: Any, *, product_id: str, asin: str | None = None,
                               sku: str | None = None, source_ref: str = "manual:onboarding",
                               expected_revision: int, actor_id: str) -> dict[str, Any]:
        session, persisted = self._load_or_init_onboarding(context)
        product_row = self.get_product(context, product_id)
        try:
            updated = _flow_add_product(
                session,
                product={
                    "product_id": product_row["id"],
                    "asin": asin if asin is not None else product_row.get("asin"),
                    "sku": sku if sku is not None else product_row.get("sku"),
                    "source_ref": source_ref,
                    "operation_id": context.operation_id,
                    "account_id": context.account_id,
                    "marketplace_id": context.marketplace_id,
                },
                expected_revision=expected_revision,
            )
        except OnboardingError as exc:
            if exc.code == "session_revision_conflict":
                raise ConflictError("A sessão de onboarding mudou no servidor; atualize antes de continuar.") from exc
            raise DomainError(exc.code, f"Mapeamento de produto inválido: {exc.code}") from exc
        return self._persist_onboarding(context, updated, persisted=persisted, expected_revision=expected_revision,
                                        actor_id=actor_id, action="onboarding:add-product")

    def add_onboarding_source(self, context: Any, *, source_ref: str, mode: str,
                              label: str | None = None, scope: str | None = None,
                              status: str = "available", expected_revision: int, actor_id: str) -> dict[str, Any]:
        session, persisted = self._load_or_init_onboarding(context)
        try:
            updated = _flow_add_source(
                session,
                source={
                    "source_ref": source_ref,
                    "mode": mode,
                    "label": label,
                    "scope": scope,
                    "status": status,
                    "context": self._onboarding_context(context),
                },
                expected_revision=expected_revision,
            )
        except OnboardingError as exc:
            if exc.code == "session_revision_conflict":
                raise ConflictError("A sessão de onboarding mudou no servidor; atualize antes de continuar.") from exc
            if exc.code == "source_conflict":
                raise ConflictError("Esta fonte já foi registrada com outro modo.") from exc
            raise DomainError(exc.code, f"Mapeamento de fonte inválido: {exc.code}") from exc
        return self._persist_onboarding(context, updated, persisted=persisted, expected_revision=expected_revision,
                                        actor_id=actor_id, action="onboarding:add-source")

    def resolve_onboarding_contradiction(self, context: Any, *, field: str, value: Any,
                                         source_type: str, source_ref: str,
                                         expected_revision: int, actor_id: str) -> dict[str, Any]:
        session, persisted = self._load_or_init_onboarding(context)
        try:
            updated = _flow_resolve_contradiction(
                session, field=field, value=value, source_type=source_type,
                source_ref=source_ref, expected_revision=expected_revision,
            )
        except OnboardingError as exc:
            if exc.code == "session_revision_conflict":
                raise ConflictError("A sessão de onboarding mudou no servidor; atualize antes de continuar.") from exc
            raise DomainError(exc.code, f"Resolução de contradição inválida: {exc.code}") from exc
        return self._persist_onboarding(context, updated, persisted=persisted, expected_revision=expected_revision,
                                        actor_id=actor_id, action="onboarding:resolve-contradiction")

    def prepare_onboarding_diagnostic(self, context: Any, *, command_id: str,
                                      expected_revision: int, actor_id: str) -> dict[str, Any]:
        session, persisted = self._load_or_init_onboarding(context)
        sources = session.get("sources") or []
        access_available = any(isinstance(item, Mapping) and item.get("status", "available") == "available" for item in sources)
        try:
            prepared = _flow_prepare_diagnostic(session, command_id=command_id, access_available=access_available)
            updated = record_diagnostic_preparation(session, prepared=prepared, expected_revision=expected_revision, strict_payload=True)
            if prepared.get("status") == "ready_to_start":
                updated["status"] = "ready_to_start"
        except OnboardingError as exc:
            if exc.code in {"session_revision_conflict", "diagnostic_payload_conflict"}:
                raise ConflictError("A sessão de onboarding mudou ou o comando diverge do anterior.") from exc
            raise DomainError(exc.code, f"Preparo de diagnóstico inválido: {exc.code}") from exc
        return self._persist_onboarding(context, updated, persisted=persisted, expected_revision=expected_revision,
                                        actor_id=actor_id, action="onboarding:prepare-diagnostic", prepared=prepared)
    def offer_readiness(self, context: Any, product_id: str, *, region: str) -> dict[str, Any]:
        """Assess only the last persisted snapshot; never infer delivery or stock."""
        product = self.get_product(context, product_id)
        if not isinstance(region, str) or not region.strip():
            raise DomainError('offer_region_required', 'A região consultada é obrigatória.')
        observed = product.get('observed') or {}
        observed_at = observed.get('observed_at')
        if not observed_at:
            return {'status': 'pending', 'offer_id': product.get('sku') or product_id,
                    'marketplace_id': context.marketplace_id, 'observed_at': None,
                    'availability': 'unknown', 'stock': {'status': 'unknown', 'units': None},
                    'capacity': {'units_per_period': None, 'period': None, 'source_ref': None},
                    'delivery_context': {'region': region.strip(), 'shipping_cost': None, 'promise': None},
                    'constraints': [], 'missing_data': ['offer_snapshot', 'observed_at'],
                    'external_mutation': 'not_executed'}
        delivery = observed.get('delivery_context') if isinstance(observed.get('delivery_context'), Mapping) else {}
        facts = {**observed, 'offer_id': observed.get('offer_id') or product.get('sku') or product_id,
                 'marketplace_id': context.marketplace_id,
                 'delivery_context': {**delivery, 'region': region.strip()}}
        try:
            result = assess_offer(facts)
        except OfferReadinessError as exc:
            raise DomainError('offer_snapshot_invalid', 'O snapshot de oferta não pode ser avaliado com segurança.') from exc
        return {**result, 'product_id': product_id, 'currency': product.get('currency') or context.currency}
    def create_product(self, context: Any, **kwargs: Any) -> dict[str, Any]: return self._db().create_product(context, name=kwargs["name"], asin=kwargs.get("asin"), sku=kwargs.get("sku"), currency=kwargs.get("currency"), attributes=kwargs.get("attributes"), observed=kwargs.get("observed"), idempotency_key=kwargs.get("idempotency_key"))
    def update_product(self, context: Any, product_id: str, *, expected_version: int = 1, name: str | None = None) -> dict[str, Any]: return self._db().update_product(context, product_id, expected_version=expected_version, name=name)
    def archive_product(self, context: Any, product_id: str, *, expected_version: int = 1) -> dict[str, Any]: return self._db().archive_product(context, product_id, expected_version=expected_version)

    def archive_products(self, context: Any, *, items: list[Mapping[str, Any]], idempotency_key: str | None = None) -> dict[str, Any]:
        reader = getattr(self._db(), "archive_products", None)
        if reader is not None:
            return reader(context, items=items, idempotency_key=idempotency_key)
        archived, conflicts = [], []
        for item in items:
            try:
                archived.append(self._db().archive_product(context, item["product_id"], expected_version=int(item.get("expected_version", 1))))
            except Exception:
                conflicts.append({"product_id": item["product_id"], "reason": "conflict_or_not_found"})
        return {"status": "partial" if conflicts else "completed", "items": archived, "conflicts": conflicts,
                "requested": len(items), "external_mutation": False, "idempotency_key": idempotency_key}
    def list_cases(self, context: Any) -> list[dict[str, Any]]: return self._db().list_cases(context)  # type: ignore[attr-defined]
    def create_case(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        return self._db().create_case(context, report=kwargs["report"], hypothesis=kwargs["hypothesis"],
                                      scope=kwargs.get("scope"), evidence_refs=kwargs.get("evidence_refs"),
                                      idempotency_key=kwargs.get("idempotency_key"))
    def get_case(self, context: Any, case_id: str) -> dict[str, Any]: return self._db().get_case(context, case_id)  # type: ignore[attr-defined]
    def transition_case(self, context: Any, case_id: str, status: str, evidence: bool = False, expected_version: int = 1) -> dict[str, Any]:
        case = self.get_case(context, case_id)
        if not case:
            raise DomainError('case_not_found', 'Caso não encontrado no contexto atual.')
        if status not in Workflow.ALLOWED.get(case['status'], set()):
            raise DomainError('invalid_transition', 'Transição de caso não permitida.')
        if status == 'completed':
            verified = any(e.get('metadata', {}).get('case_id') == case_id and
                           e.get('metadata', {}).get('verification_result') == 'passed'
                           for e in self._db().list_evidences(context))
            if not verified:
                raise DomainError('verification_required', 'Conclusão exige evidência persistida de verificação.')
        return self._db().update_case(context, case_id, expected_version=expected_version, status=status, verified=status == 'completed')
    def list_tasks(self, context: Any, case_id: str | None = None) -> list[dict[str, Any]]: return self._db().list_tasks(context, case_id=case_id)  # type: ignore[attr-defined]
    def create_task(self, context: Any, **kwargs: Any) -> dict[str, Any]: return self._db().create_task(context, case_id=kwargs["case_id"], title=kwargs["title"], assignee=kwargs["assignee"], criterion=kwargs["criterion"], priority=kwargs.get("priority", 0), depends_on=list(kwargs.get("depends_on", ())), idempotency_key=kwargs.get("idempotency_key"))

    def prioritize_case_task(self, context: Any, case_id: str, **kwargs: Any) -> dict[str, Any]:
        return self._db().prioritize_case_task(context, case_id, task_id=kwargs["task_id"], expected_version=kwargs["expected_version"],
                                               impact=kwargs["impact"], urgency=kwargs["urgency"], confidence=kwargs["confidence"],
                                               cost=kwargs["cost"], effort=kwargs["effort"], criticality=kwargs.get("criticality", 0.0),
                                               actor_id=kwargs["actor_id"], correlation_id=kwargs["correlation_id"])

    def record_case_recurrence(self, context: Any, case_id: str, **kwargs: Any) -> dict[str, Any]:
        return self._db().record_case_recurrence(context, case_id, recurrence_key=kwargs["recurrence_key"], reason=kwargs["reason"],
                                                 evidence_refs=list(kwargs["evidence_refs"]), expected_version=kwargs["expected_version"],
                                                 actor_id=kwargs["actor_id"], correlation_id=kwargs["correlation_id"])
    def reassign_task(self, context: Any, task_id: str, *, assignee: str, expected_version: int) -> dict[str, Any]:
        if not isinstance(assignee, str) or not assignee.strip():
            raise DomainError("assignee_required", "Informe o novo responsável pela tarefa.")
        tasks = self._db().list_tasks(context)
        existing = next((t for t in tasks if str(t.get("id")) == str(task_id)), None)
        if not existing:
            raise DomainError("task_not_found", "Tarefa não encontrada no contexto autorizado.")
        if existing.get("status") == "completed":
            raise DomainError("task_completed", "Tarefa concluída não pode ser reatribuída.")
        return self._db().update_task(context, task_id, expected_version=expected_version, assignee=assignee.strip())
    def list_proposals(self, context: Any) -> list[dict[str, Any]]: return self._db().list_proposals(context)  # type: ignore[attr-defined]

    def list_knowledge_rules(self, context: Any, *, rule_ref: str | None = None,
                             status: str | None = None, latest_only: bool = True) -> list[dict[str, Any]]:
        return self._db().list_knowledge_rules(context, rule_ref=rule_ref, status=status, latest_only=latest_only)

    def create_knowledge_rule(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        return self._db().create_knowledge_rule(context, **kwargs)

    def create_knowledge_rule_revision(self, context: Any, rule_id: str, **kwargs: Any) -> dict[str, Any]:
        return self._db().create_knowledge_rule_revision(context, rule_id, **kwargs)

    def retire_knowledge_rule(self, context: Any, rule_id: str, **kwargs: Any) -> dict[str, Any]:
        return self._db().retire_knowledge_rule(context, rule_id, **kwargs)

    def create_proposal(self, context: Any, **kwargs: Any) -> dict[str, Any]:
        proposal = self._db().create_proposal(context, case_id=kwargs["case_id"], offer_ref=kwargs["offer_id"], revision=1, payload=kwargs["desired"], idempotency_key=kwargs.get("idempotency_key"))
        if hasattr(self._db(), "record_listing_version"):
            self._db().record_listing_version(
                context, product_id=None, sku=str(kwargs["offer_id"]), stage="draft", revision=1,
                payload=kwargs["desired"], proposal_id=proposal["id"], created_by="operator",
            )
        return proposal
    def create_proposal_revision(self, context: Any, proposal_id: str, *, expected_revision: int,
                                 payload: Mapping[str, Any], idempotency_key: str | None = None) -> dict[str, Any]:
        return self._db().create_proposal_revision(context, proposal_id, expected_revision=expected_revision,
                                                   payload=payload, idempotency_key=idempotency_key)
    def attach_proposal_evidence(self, context: Any, proposal_id: str, *, revision: int,
                                 evidence_ids: list[str], actor_id: str) -> dict[str, Any]:
        return self._db().attach_proposal_evidence(context, proposal_id, revision=revision,
                                                   evidence_ids=evidence_ids, actor_id=actor_id)
    def list_proposal_evidence(self, context: Any, proposal_id: str, *, revision: int) -> list[dict[str, Any]]:
        return self._db().list_proposal_evidence(context, proposal_id, revision=revision)
    def decide_proposal(self, context: Any, proposal_id: str, revision_id: str, *, payload_hash: str,
                        actor_id: str, decision: str, reason: str | None = None,
                        idempotency_key: str | None = None) -> dict[str, Any]:
        if not str(revision_id).isdigit() or int(revision_id) < 1:
            raise DomainError('invalid_revision', 'Revisão de proposta inválida.')
        decision_row = ApprovalService(self._db()).decide(context, proposal_id, revision=int(revision_id),
                                                          payload_hash=payload_hash, actor_id=actor_id,
                                                          decision=decision, reason=reason,
                                                          idempotency_key=idempotency_key)
        if decision == 'approved' and hasattr(self._db(), 'record_listing_version'):
            self._db().record_listing_version(
                context, product_id=None, sku=str(decision_row.get('proposal_id') or proposal_id),
                stage='approved', revision=int(revision_id), payload=decision_row.get('payload') or {},
                proposal_id=proposal_id, approval_id=decision_row.get('id'), created_by=actor_id,
            )
        return decision_row
    def approve_proposal(self, context: Any, proposal_id: str, revision_id: str, *, payload_hash: str,
                         actor_id: str = "system", reason: str | None = None,
                         idempotency_key: str | None = None) -> dict[str, Any]:
        return self.decide_proposal(context, proposal_id, revision_id, payload_hash=payload_hash,
                                    actor_id=actor_id, decision='approved', reason=reason,
                                    idempotency_key=idempotency_key)

    def revoke_proposal(self, context: Any, proposal_id: str, revision_id: str, *, actor_id: str,
                        reason: str, idempotency_key: str | None = None) -> dict[str, Any]:
        if not str(revision_id).isdigit() or int(revision_id) < 1:
            raise DomainError('invalid_revision', 'Revisão de proposta inválida.')
        return self._db().revoke_approval(context, proposal_id, revision=int(revision_id), actor_id=actor_id,
                                          reason=reason, idempotency_key=idempotency_key)

    def list_approvals(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]:
        return self._db().list_approvals(context, proposal_id=proposal_id)
    def create_notification(self, context: Any, *, event: Mapping[str, Any], recipient_id: str,
                            idempotency_key: str | None = None) -> dict[str, Any]:
        return self._db().create_notification(context, event=event, recipient_id=recipient_id,
                                               idempotency_key=idempotency_key)
    def list_notifications(self, context: Any, *, actor_id: str, unread_only: bool = False,
                           severity: str | None = None, event_type: str | None = None,
                           delivery_status: str | None = None, cursor: int = 0,
                           limit: int = 50, grouped: bool = False) -> dict[str, Any]:
        filters = {'recipient_id': actor_id, 'unread_only': unread_only,
                   'severity': severity, 'event_type': event_type,
                   'cursor': cursor, 'limit': limit}
        if delivery_status is not None:
            filters['delivery_status'] = delivery_status
        result = self._db().list_notifications(context, **filters)
        if not grouped:
            return result
        items = group_notifications(result.get('items', []))
        return {**result, 'items': items, 'total': len(items), 'next_cursor': None, 'grouped': True}
    def mark_notification_read(self, context: Any, notification_id: str, *, actor_id: str,
                               expected_version: int | None = None) -> dict[str, Any]:
        return self._db().mark_notification_read(context, notification_id, recipient_id=actor_id,
                                                  expected_version=expected_version)
    def reconcile_notification_delivery(self, context: Any, notification_id: str, *, actor_id: str,
                                        provider_status: str | None,
                                        expected_version: int | None = None) -> dict[str, Any]:
        return self._db().reconcile_notification_delivery(
            context, notification_id, recipient_id=actor_id,
            provider_status=provider_status, expected_version=expected_version)
    def prepare_notification_delivery(self, context: Any, notification_id: str, *, actor_id: str,
                                      channel: str) -> dict[str, Any]:
        """Prepare a delivery after recipient/context recheck; never dispatches."""
        repository = self._db()
        lookup = getattr(repository, 'get_notification', None)
        item = (lookup(context, notification_id, recipient_id=actor_id)
                if callable(lookup) else next((candidate for candidate in repository.list_notifications(
                    context, recipient_id=actor_id, limit=100).get('items', [])
                    if str(candidate.get('id')) == str(notification_id)), None))
        if not item:
            raise DomainError('notification_not_found', 'Notificação não encontrada no contexto autorizado.')
        if 'recipient_ids' not in item:
            item = {**item, 'recipient_ids': [item.get('recipient_id')]}
        preferences = self._db().get_notification_preferences(context, recipient_id=actor_id)
        channels = preferences.get('channels') if isinstance(preferences, Mapping) else {}
        configured = channel == 'internal' or bool(isinstance(channels, Mapping) and channels.get(channel))
        try:
            result = prepare_delivery(item, recipient_id=actor_id,
                                      channel=channel,
                                      context={'operation_id': context.operation_id,
                                               'account_id': context.account_id,
                                               'marketplace_id': context.marketplace_id},
                                      authorized=True, configured=configured)
        except NotificationError as exc:
            raise DomainError('notification_delivery_invalid', 'A preparação de entrega não é válida.') from exc
        preference_frequency = preferences.get('frequency', 'immediate') if isinstance(preferences, Mapping) else 'immediate'
        quiet_hours = preferences.get('quiet_hours') if isinstance(preferences, Mapping) else None
        if preference_frequency in {'off', 'digest'} or quiet_hours:
            quiet_window = None
            if isinstance(quiet_hours, Mapping) and quiet_hours:
                quiet_window = {'start': quiet_hours.get('start', quiet_hours.get('from')),
                                'end': quiet_hours.get('end', quiet_hours.get('to'))}
            try:
                try:
                    local_zone = ZoneInfo(str(getattr(context, 'timezone', 'UTC') or 'UTC'))
                except Exception:
                    local_zone = timezone.utc
                policy = evaluate_notification_policy(
                    {'notification_id': notification_id, 'severity': item.get('severity', 'notice')},
                    {'channel': channel, 'frequency': preference_frequency, 'quiet_window': quiet_window},
                    at=datetime.now(local_zone).strftime('%H:%M'))
            except NotificationPolicyError as exc:
                raise DomainError('notification_policy_invalid', 'A política de notificação é inválida.') from exc
            if policy.get('status') == 'suppressed':
                return {**policy, 'configured': configured, 'content': None,
                        'external_mutation': 'not_executed'}
            if policy.get('status') == 'queued_digest':
                return {**result, 'reason': 'queued_digest', 'frequency': 'digest',
                        'configured': configured, 'external_mutation': 'not_executed'}
        return {**result, 'configured': configured, 'external_mutation': 'not_executed'}

    def notification_delivery_history(self, context: Any, notification_id: str, *,
                                      actor_id: str | None = None, limit: int = 50,
                                      cursor: str | None = None) -> dict[str, Any]:
        """Return redacted delivery preparation/reconciliation events for one notification."""
        if actor_id is not None:
            repository = self._db()
            lookup = getattr(repository, 'get_notification', None)
            found = (lookup(context, notification_id, recipient_id=actor_id)
                     if callable(lookup) else next((item for item in repository.list_notifications(
                         context, recipient_id=actor_id, limit=100).get('items', [])
                         if str(item.get('id')) == str(notification_id)), None))
            if not found:
                raise DomainError('notification_not_found', 'Notificação não encontrada no contexto autorizado.')
        try:
            page = self._db().list_audit_page(
                context, limit=limit, cursor=cursor, object_type='notification_delivery', object_id=notification_id)
        except AttributeError as exc:
            raise DomainError('notification_delivery_history_unavailable',
                              'O histórico de entrega ainda não está disponível neste repositório.') from exc
        actions = {'notification:delivery-preview', 'notification:delivery-reconcile'}
        items: list[dict[str, Any]] = []
        for event in page.get('items', []):
            if event.get('action') not in actions:
                continue
            metadata = event.get('metadata') if isinstance(event.get('metadata'), Mapping) else {}
            items.append({
                'event_id': event.get('id'),
                'action': event.get('action'),
                'result': event.get('result'),
                'occurred_at': event.get('occurred_at'),
                'channel': metadata.get('channel'),
                'provider_status': metadata.get('provider_status'),
                'version': metadata.get('version'),
            })
        return {'notification_id': notification_id, 'items': items,
                'next_cursor': page.get('next_cursor'),
                'coverage': page.get('coverage', 'complete'),
                'external_mutation': 'not_executed'}

    def get_notification_preferences(self, context: Any, *, actor_id: str) -> dict[str, Any]:
        return self._db().get_notification_preferences(context, recipient_id=actor_id)
    def update_notification_preferences(self, context: Any, *, actor_id: str,
                                        channels: Mapping[str, Any], frequency: str,
                                        quiet_hours: Mapping[str, Any], expected_version: int | None = None) -> dict[str, Any]:
        return self._db().update_notification_preferences(context, recipient_id=actor_id, channels=channels,
                                                          frequency=frequency, quiet_hours=quiet_hours,
                                                          expected_version=expected_version, actor_id=actor_id)
    def list_audit_page(self, context: Any, **filters: Any) -> dict[str, Any]:
        return self._db().list_audit_page(context, **filters)
    def report_history(self, context: Any, *, limit: int = 50, cursor: int = 0) -> dict[str, Any]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise DomainError('invalid_limit', 'O limite deve estar entre 1 e 100.')
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise DomainError('cursor_invalid', 'Cursor inválido.')
        repository = self._db()
        page_lookup = getattr(repository, 'list_evidences_page', None)
        page_result = (page_lookup(context, source_type='manual:business_report', limit=limit, cursor=cursor)
                       if callable(page_lookup) else None)
        if page_result is not None:
            reports = page_result['items']
            total = page_result['total']
            next_cursor = page_result['next_cursor']
            has_partial = page_result['has_partial']
        else:
            reports = [item for item in repository.list_evidences(context) if item.get('source_type') == 'manual:business_report']
            reports.sort(key=lambda item: (str(item.get('collected_at', '')), str(item.get('id', ''))), reverse=True)
            total = len(reports)
            page = reports[cursor:cursor + limit]
            next_cursor = cursor + len(page) if cursor + len(page) < total else None
            reports = page
            has_partial = any(bool((item.get('metadata') or {}).get('warnings')) for item in repository.list_evidences(context)
                              if item.get('source_type') == 'manual:business_report')
        items = []
        for report in reports:
            metadata = report.get('metadata') or {}
            rows = metadata.get('rows') or []
            items.append({'evidence_id': report['id'], 'name': report['source_ref'], 'checksum': report['checksum'],
                          'period': metadata.get('period'), 'rows_count': len(rows),
                          'coverage': 'partial' if metadata.get('warnings') else 'complete',
                          'warnings': list(metadata.get('warnings') or []), 'collected_at': report['collected_at']})
        coverage = 'partial' if has_partial else 'complete'
        return {'items': items, 'next_cursor': next_cursor, 'total': total, 'coverage': coverage}
    def compare_reports(self, context: Any, *, report_id: str, period: Mapping[str, Any],
                        baseline: Mapping[str, Any], current: Mapping[str, Any], metric_ref: str,
                        confounders: list[str], evidence_refs: list[str]) -> dict[str, Any]:
        available = {str(item['id']) for item in self._db().list_evidences(context)}
        missing = [ref for ref in evidence_refs if ref not in available]
        if missing:
            raise DomainError('evidence_scope_denied', 'A comparação referencia evidência fora do contexto autorizado.')
        scope = {'operation_id': context.operation_id, 'account_id': context.account_id,
                 'marketplace_id': context.marketplace_id}
        try:
            result = build_comparison_report(report_id=report_id, context=scope, period=period,
                baseline=baseline, current=current, metric_ref=metric_ref,
                confounders=confounders, evidence_refs=evidence_refs)
        except ResultReportError as exc:
            raise DomainError('report_invalid', f'Relatório inválido: {exc.code}.') from exc
        result['external_mutation'] = False
        return result
    def qualify_pilot(self, context: Any, *, isolation_verified: bool,
                      access_denial_verified: bool, secret_redaction_verified: bool,
                      audit_verified: bool, restore_verified: bool,
                      external_actions_unknown: bool, evidence_refs: list[str],
                      actor_id: str) -> dict[str, Any]:
        available = {str(item['id']) for item in self._db().list_evidences(context)}
        try:
            return qualify_pilot(isolation_verified=isolation_verified,
                access_denial_verified=access_denial_verified,
                secret_redaction_verified=secret_redaction_verified,
                audit_verified=audit_verified, restore_verified=restore_verified,
                external_actions_unknown=external_actions_unknown,
                evidence_refs=evidence_refs, available_evidence_refs=available,
                actor_id=actor_id)
        except PilotGateError as exc:
            raise DomainError('pilot_qualification_invalid', f'Qualificação inválida: {exc.code}.') from exc
    def check_dispatch(self, context: Any, proposal_id: str, revision_id: str, *, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not str(revision_id).isdigit() or int(revision_id) < 1:
            raise DomainError('invalid_revision', 'Revisão de proposta inválida.')
        # Dispatch-check is a real precondition gate, not merely an approval
        # lookup.  A persisted pause barrier must prevent the operator from
        # preparing a new external action while the operation is halted.
        pause = self._db().get_pause(context)
        if pause.get('status') != 'running':
            raise DomainError('pause_barrier_active', 'Despacho retido pela barreira de pausa persistida.')
        approval = ApprovalService(self._db()).applicable_for_dispatch(context, proposal_id, revision=int(revision_id), payload=payload)
        return {'status': 'allowed', 'approval': approval, 'pause_generation': pause.get('generation', 0), 'external_execution': False}
    def prepare_execution(self, context: Any, *, proposal_id: str, revision_id: str, payload: Mapping[str, Any], idempotency_key: str, mode: str = 'assisted', autonomy_rule_id: str | None = None) -> dict[str, Any]:
        if not str(revision_id).isdigit() or int(revision_id) < 1:
            raise DomainError('invalid_revision', 'Revisão de proposta inválida.')
        extra = {'autonomy_rule_id': autonomy_rule_id} if autonomy_rule_id is not None else {}
        return self._db().prepare_execution(context, proposal_id=proposal_id, revision=int(revision_id), payload=payload, idempotency_key=idempotency_key, mode=mode, **extra)
    def list_executions(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]:
        return self._db().list_executions(context, proposal_id=proposal_id)
    def list_in_flight_executions(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]:
        repository = self._db()
        # Keep the service contract compatible with lightweight adapters used
        # by browser/integration tests and older deployments while the
        # persisted repository rolls out the indexed query.
        if hasattr(repository, 'list_in_flight_executions'):
            return repository.list_in_flight_executions(context, proposal_id=proposal_id)
        return [item for item in repository.list_executions(context, proposal_id=proposal_id)
                if item.get('status') in {'sent_assisted', 'unknown', 'partial'}]
    def prepare_publication_attempt(self, context: Any, *, proposal_id: str, revision_id: str,
                                    payload: Mapping[str, Any], idempotency_key: str,
                                    actor_id: str) -> dict[str, Any]:
        if not str(revision_id).isdigit() or int(revision_id) < 1:
            raise DomainError('invalid_revision', 'Revisão de proposta inválida.')
        result = self._db().prepare_publication_attempt(context, proposal_id=proposal_id,
                                                        revision=int(revision_id), payload=payload,
                                                        idempotency_key=idempotency_key, actor_id=actor_id)
        result['external_mutation'] = False
        return result
    def list_publication_attempts(self, context: Any, *, proposal_id: str | None = None) -> list[dict[str, Any]]:
        return self._db().list_publication_attempts(context, proposal_id=proposal_id)
    def send_publication_attempt(self, context: Any, attempt_id: str, *, expected_version: int,
                                 idempotency_key: str, execute_external: bool = False,
                                 authorized_reference: str | None = None) -> dict[str, Any]:
        if execute_external:
            # The database remains the source of truth for the approved payload;
            # the external connector is called only after the route has required
            # the execute permission and the caller supplied the approval ref.
            if not authorized_reference or not str(authorized_reference).strip():
                raise DomainError('publication_authorization_required', 'Escrita externa exige referência de aprovação.')
            attempt = self._db().get_publication_attempt(context, attempt_id)
            if not attempt:
                raise DomainError('publication_attempt_not_found', 'Tentativa de publicação não encontrada.')
            payload = attempt.get('payload') or {}
            if not isinstance(payload, Mapping):
                raise DomainError('publication_payload_invalid', 'Payload de publicação inválido.')
            # Re-read the immutable approval immediately before the connector
            # call. A proposal may have been revoked after preparation; the
            # worker must fail closed and must not send a stale attempt.
            ApprovalService(self._db()).applicable_for_dispatch(
                context, str(attempt.get('proposal_id')), revision=int(attempt.get('revision') or 0), payload=payload,
            )
            sku = str(payload.get('sku') or payload.get('seller_sku') or '').strip()
            patch_payload = payload.get('sp_api_payload') or payload.get('patch_payload')
            if patch_payload is None and {'productType', 'patches'} <= set(payload):
                patch_payload = {'productType': payload['productType'], 'patches': payload['patches']}
            if not sku or not isinstance(patch_payload, Mapping):
                raise DomainError('publication_sp_api_payload_required', 'Escrita exige sku e payload SP-API (productType/patches).')
            provider = SpApiListingsWriteClient()
            result = provider.submit_listing_patch(
                seller_id=str(getattr(context, 'account_id', '') or context['account_id']),
                marketplace_id=str(getattr(context, 'marketplace_id', '') or context['marketplace_id']),
                sku=sku, payload=patch_payload, authorized_reference=str(authorized_reference).strip(),
            )
            if result.get('status') != 'submitted':
                return {**attempt, **result, 'status': 'blocked', 'external_mutation': False}
            sent = self._db().send_publication_attempt(
                context, attempt_id, expected_version=expected_version,
                idempotency_key=idempotency_key,
            )
            return {**sent, **result, 'status': 'awaiting_confirmation', 'external_mutation': True,
                    'next_action': 'read_listing_and_reconcile'}
        result = self._db().send_publication_attempt(context, attempt_id,
                                                     expected_version=expected_version,
                                                     idempotency_key=idempotency_key)
        result['external_mutation'] = False
        return result
    def reconcile_publication_attempt(self, context: Any, attempt_id: str, *, expected_version: int,
                                      outcome: str, external_reference: str | None = None,
                                      verification: Mapping[str, Any] | None = None) -> dict[str, Any]:
        result = self._db().reconcile_publication_attempt(context, attempt_id,
                                                           expected_version=expected_version,
                                                           outcome=outcome,
                                                           external_reference=external_reference,
                                                           verification=verification)
        try:
            _reconcile_publication(
                {"attempt_id": attempt_id, "proposal_id": result.get("proposal_id"),
                 "context": {"operation_id": context.operation_id, "account_id": context.account_id, "marketplace_id": context.marketplace_id},
                 "external_mutation": False},
                provider_status="confirmed" if outcome == "confirmed" else ("partial" if outcome == "partial" else "unknown"),
                observed=dict(verification) if verification else None,
                observed_at=datetime.now(timezone.utc).isoformat(),
                idempotency_key=str(result.get("idempotency_key") or f"rec-{attempt_id}"),
                attempt_id=attempt_id,
            )
        except PublicationReconciliationError:
            pass
        if hasattr(self._db(), "record_listing_version"):
            self._db().record_listing_version(
                context, product_id=None, sku=str(result.get("proposal_id") or attempt_id),
                stage="published" if outcome == "confirmed" else "pending",
                revision=int(result.get("revision") or 1), payload=result.get("verification") or {},
                proposal_id=result.get("proposal_id"), publication_attempt_id=attempt_id, created_by="reconciliation",
            )
        result['external_mutation'] = False
        return result
    def send_execution(self, context: Any, execution_id: str, *, expected_version: int, idempotency_key: str) -> dict[str, Any]:
        return self._db().send_execution(context, execution_id, expected_version=expected_version, idempotency_key=idempotency_key)
    def reconcile_execution(self, context: Any, execution_id: str, *, expected_version: int, outcome: str, external_reference: str | None = None, verification: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return self._db().reconcile_execution(context, execution_id, expected_version=expected_version, outcome=outcome, external_reference=external_reference, verification=verification)
    def prepare_compensation(self, context: Any, *, execution_id: str, desired_after: Mapping[str, Any], idempotency_key: str) -> dict[str, Any]:
        """Create a new, approval-bound proposal instead of assuming rollback."""
        execution = self._db().get_execution(context, execution_id)
        if not execution:
            raise DomainError('execution_not_found', 'Execução não encontrada no contexto autorizado.')
        proposals = self._db().list_proposals(context)
        source = next((item for item in proposals if str(item.get('id')) == str(execution.get('proposal_id')) and int(item.get('revision') or 0) == int(execution.get('revision') or 0)), None)
        if not source:
            raise DomainError('proposal_not_found', 'Proposta de origem não encontrada para compensação.')
        if not isinstance(desired_after, Mapping) or not desired_after:
            raise DomainError('compensation_payload_required', 'Compensação exige um estado posterior explícito.')
        payload = {'compensation': True, 'source_execution_id': str(execution_id),
                   'source_revision': int(execution.get('revision') or 0),
                   'before': execution.get('payload') or source.get('payload') or {},
                   'after': dict(desired_after),
                   'irreversibility_notice': 'A compensação é uma nova proposta; efeitos externos já consumados não são presumidos reversíveis.'}
        proposal = self._db().create_proposal_revision(context, str(execution['proposal_id']),
                                                        expected_revision=int(execution['revision']),
                                                        payload=payload, idempotency_key=idempotency_key)
        return {'status': 'draft', 'authorization_required': True, 'proposal': proposal,
                'source_execution_id': str(execution_id), 'before': payload['before'],
                'after': payload['after'], 'external_mutation': False}
    def get_pause(self, context: Any) -> dict[str, Any]:
        return self._db().get_pause(context)
    def request_pause(self, context: Any, *, actor_id: str, reason: str) -> dict[str, Any]:
        return self._db().request_pause(context, actor_id=actor_id, reason=reason)
    def confirm_pause(self, context: Any, *, actor_id: str, expected_version: int) -> dict[str, Any]:
        return self._db().confirm_pause(context, actor_id=actor_id, expected_version=expected_version)
    def resume_pause(self, context: Any, *, actor_id: str, expected_version: int) -> dict[str, Any]:
        return self._db().resume_pause(context, actor_id=actor_id, expected_version=expected_version)
    def create_execution_export(self, context: Any, *, actor_id: str, ttl_seconds: int = 900, idempotency_key: str | None = None) -> dict[str, Any]:
        items = [Redactor.value(item) for item in self._db().list_executions(context)]
        payload = {'schema': 'team_amazon.execution_export.v1', 'context': {
            'operation_id': context.operation_id, 'account_id': context.account_id,
            'marketplace_id': context.marketplace_id},
            'definitions': {'status': 'prepared|sent_assisted|confirmed|partial|unknown|failed|paused',
                            'mode': 'assisted|simulated', 'external_execution': False}, 'items': items}
        return self._db().create_export(context, kind='executions', payload=payload, actor_id=actor_id,
                                        ttl_seconds=ttl_seconds, idempotency_key=idempotency_key)
    def create_report_export(self, context: Any, *, report: Mapping[str, Any], actor_id: str,
                             ttl_seconds: int = 900, idempotency_key: str | None = None) -> dict[str, Any]:
        if not isinstance(report, Mapping) or not report.get('report_id') or not report.get('period'):
            raise DomainError('report_export_invalid', 'Exportação exige report_id e período.')
        scope = {'operation_id': context.operation_id, 'account_id': context.account_id,
                 'marketplace_id': context.marketplace_id}
        evidence_refs = report.get('evidence_refs', [])
        if evidence_refs is None:
            evidence_refs = []
        if not isinstance(evidence_refs, (list, tuple)) or any(
                not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise DomainError('report_export_invalid', 'As evidências do relatório são inválidas.')
        if evidence_refs:
            available = {str(item['id']) for item in self._db().list_evidences(context)}
            missing = [ref for ref in evidence_refs if ref not in available]
            if missing:
                raise DomainError('evidence_scope_denied', 'A exportação referencia evidência fora do contexto autorizado.')
        supplied_context = report.get('context')
        if supplied_context is not None:
            if not isinstance(supplied_context, Mapping) or any(str(supplied_context.get(key)) != value for key, value in scope.items()):
                raise DomainError('report_export_scope_conflict', 'Relatório não pertence ao contexto autorizado.')
        payload = {'schema': 'team_amazon.report_export.v1', 'context': scope,
                   'definitions': {'coverage': 'complete|partial', 'causal_claim': False,
                                   'external_mutation': False}, 'report': Redactor.value(dict(report))}
        return self._db().create_export(context, kind='reports', payload=payload, actor_id=actor_id,
                                        ttl_seconds=ttl_seconds, idempotency_key=idempotency_key)
    def get_export(self, context: Any, export_id: str) -> dict[str, Any] | None:
        export = self._db().get_export(context, export_id)
        if not export:
            return None
        # Idempotency keys are command metadata, not download content.
        return {key: value for key, value in export.items() if key != 'idempotency_key'}
    def list_exports(self, context: Any, *, kind: str | None = None,
                    limit: int = 50, cursor: int = 0) -> dict[str, Any]:
        return {**self._db().list_exports(context, kind=kind, limit=limit, cursor=cursor),
                'external_mutation': False}
    def get_export_metadata(self, context: Any, export_id: str) -> dict[str, Any] | None:
        export = self._db().get_export(context, export_id)
        if not export:
            return None
        payload = export.get('payload') or {}
        report = payload.get('report') if isinstance(payload.get('report'), Mapping) else {}
        definitions = payload.get('definitions') if isinstance(payload.get('definitions'), Mapping) else {}
        return {'id': export['id'], 'kind': export['kind'], 'checksum': export['checksum'],
                'created_by': export['created_by'], 'created_at': export['created_at'],
                'expires_at': export['expires_at'], 'schema': payload.get('schema'),
                'report_id': report.get('report_id'), 'period': report.get('period'),
                'item_count': len(payload.get('items') or []),
                'coverage': report.get('coverage') or definitions.get('coverage', 'complete'),
                'causal_claim': bool(report.get('causal_claim', definitions.get('causal_claim', False))),
                'external_mutation': False}
    def run_diagnostic(self, scope: ContextScope, specialty: str, payload: Mapping[str, Any]) -> dict[str, Any]: return _diagnostic(scope, specialty, payload)
    def converse(self, scope: ContextScope, **kwargs: Any) -> dict[str, Any]:
        with self._generation_lock:
            return self._converse_locked(scope, **kwargs)

    def dispatch_orchestrator_tasks(self, scope: ContextScope, *, case_id: str,
                                    command_id: str, tasks: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """Materialize planned specialist work in the durable agent queue.

        Planning remains advisory until its tasks are persisted as jobs.  The
        idempotency key is derived from the conversation and task identity, so
        retries after a request timeout cannot duplicate specialist work.
        Lightweight test backends may omit the queue method; in that case the
        planner still returns its durable session/plan response unchanged.
        """
        enqueue = getattr(self._db(), "enqueue_agent_job", None)
        if not callable(enqueue):
            return []
        jobs: list[dict[str, Any]] = []
        for item in tasks:
            specialty = str(item.get("specialty") or "").strip().lower()
            task_id = str(item.get("task_id") or "").strip()
            if not specialty or specialty == "orchestrator" or not task_id:
                continue
            stable_task_id = str(uuid5(NAMESPACE_URL, f"team-amazon:{command_id}:{task_id}"))
            payload = {
                "objective": str(item.get("goal") or ""),
                "completion": str(item.get("completion") or "evidence reviewed"),
                "depends_on": [str(dep) for dep in (item.get("depends_on") or [])],
                "orchestrator_command_id": command_id,
                "orchestrator_task_id": task_id,
                "read_only": True,
            }
            jobs.append(enqueue(
                scope,
                specialty=specialty,
                payload=payload,
                case_id=case_id,
                task_id=stable_task_id,
                agent_version="v1",
                currency="USD",
                idempotency_key=f"orchestrator:{command_id}:{task_id}",
            ))
        return jobs

    def _converse_locked(self, scope: ContextScope, **kwargs: Any) -> dict[str, Any]:
        snapshot = self._db().dashboard_snapshot(scope)
        source = 'conversation:' + kwargs['command_id']
        cached = next((e['metadata'] for e in snapshot['evidences'] if e['source_type'] == source), None)
        if cached:
            if cached['message'] != kwargs['message']:
                raise DomainError('idempotency_conflict', 'Esta solicitação já foi usada com outra mensagem.')
            return cached['response']
        # Do not invoke the model or create a case/jobs while the product
        # target is ambiguous.  A scoped conversation may omit product_id,
        # but that is only safely resolvable when exactly one product exists.
        products_snapshot = snapshot.get('products') or []
        message_lower = str(kwargs.get('message') or '').lower()
        explicit_matches = [product for product in products_snapshot
                            if any(str(product.get(key) or '').strip().lower() in message_lower
                                   for key in ('sku', 'asin') if str(product.get(key) or '').strip())]
        selected_product = (explicit_matches[0] if len(explicit_matches) == 1
                            else products_snapshot[0] if len(products_snapshot) == 1 else None)
        if selected_product is None or not selected_product.get('id'):
            response = {
                'conversation_id': kwargs['command_id'],
                'status': 'waiting_data',
                'intent': 'diagnose',
                'missing_data': ['product_id'],
                'answer': 'Qual produto deve ser analisado? Informe o ASIN, SKU ou produto desejado.',
                'questions': ['Qual produto deve ser analisado?'],
                'facts': [], 'hypotheses': [], 'sources': [], 'plan_tasks': [],
                'conflicts': [], 'agent_jobs': [],
            }
            self._record(scope, source, {'message': kwargs['message'], 'response': response},
                         idempotency_key=source)
            return response
        products = [{'name': p['name'], 'sku': p.get('sku'),
                     'statuses': [s.get('status', []) for s in p.get('observed', {}).get('summaries', [])],
                     'issues': [{'code': i.get('code'), 'severity': i.get('severity'), 'message': str(i.get('message', ''))[:500]}
                                for i in p.get('observed', {}).get('issues', [])[:3]]}
                    for p in snapshot['products'][:20]]
        evidence_refs = [e['id'] for e in snapshot['evidences'][-20:]]
        facts = {'product': products, 'marketplace_id': scope.marketplace_id, 'evidence_refs': evidence_refs,
                 'case': [{'report': c['report'][:1000], 'status': c['status']} for c in snapshot['cases'][-5:]],
                 'evidence': [{'ref': e['id'], 'source': e['source_type'], 'observed_at': e['observed_at']}
                              for e in snapshot['evidences'][-20:]]}
        llm_env = self._llm_runtime_env()
        advice = advise_operation(facts, kwargs['message'], api_key=llm_env.get('OPENAI_API_KEY', ''),
                                  model=llm_env.get('OPENAI_MODEL', 'gpt-4.1-mini'))
        memory_entries: list[dict[str, Any]] = [{'summary': c.get('report', ''), 'status': c.get('status', '')} for c in snapshot['cases'][-10:]]
        if hasattr(self._db(), 'list_knowledge_rules'):
            for r in self._db().list_knowledge_rules(scope):
                if r.get('status') == 'active':
                    memory_entries.append({'specialty': 'rules', 'summary': r.get('title') or r.get('rule_ref', ''), 'status': 'active'})
        orchestrator = Orchestrator()
        # A contextual conversation may omit product_id when the authenticated
        # scope contains a single product; resolve it from the server snapshot
        # instead of surfacing an internal planner ValueError.
        product_id = selected_product.get('id')
        plan = orchestrator.plan(
            {
                'command_id': kwargs['command_id'],
                'objective': kwargs['message'],
                'context': {'operation_id': scope.operation_id, 'account_id': scope.account_id,
                            'marketplace_id': scope.marketplace_id, **({'product_id': product_id} if product_id else {})},
                'memory': memory_entries,
            },
            memory=memory_entries,
        )
        plan_tasks = [{'task_id': t.task_id, 'specialty': t.specialty, 'goal': t.goal,
                       'completion': t.completion, 'depends_on': list(t.depends_on), 'priority': t.priority}
                      for t in plan.tasks]
        conflicts = (orchestrator.history[-1].get('conflicts_detected') or []) if orchestrator.history else []
        case = self.create_case(scope, report=kwargs['message'], hypothesis='Aguardando evidências e definição do diagnóstico.',
                                idempotency_key='conversation:' + kwargs['command_id'])
        response = {'case_id': case['id'], 'conversation_id': kwargs['command_id'], 'status': 'advice',
                    'answer': advice['answer'] + ('\n\nPara avançar: ' + ' '.join(advice['questions']) if advice['questions'] else ''),
                    'questions': advice['questions'], 'facts': advice['facts'], 'hypotheses': advice['hypotheses'],
                    'missing_data': advice['missing_data'], 'sources': advice['evidence_refs'],
                    'plan_tasks': plan_tasks, 'conflicts': conflicts}
        response['references'] = [{'id': e['id'], 'source': e['source_type'], 'title': e['source_ref'],
                                  'revision': str(e['version']), 'observed_at': e['observed_at'], 'access': 'available'}
                                 for e in snapshot['evidences'] if e['id'] in advice['evidence_refs']]
        jobs = self.dispatch_orchestrator_tasks(
            scope, case_id=str(case['id']), command_id=str(kwargs['command_id']), tasks=plan_tasks,
        )
        response['agent_jobs'] = [
            {key: job.get(key) for key in ('id', 'task_id', 'specialty', 'status', 'version')}
            for job in jobs
        ]
        if hasattr(self._db(), 'save_orchestrator_session_plan'):
            self._db().save_orchestrator_session_plan(
                scope, command_id=kwargs['command_id'], objective=kwargs['message'],
                intent=orchestrator.commands.get(kwargs['command_id'], {}).get('intent', 'diagnose'),
                status=plan.status, response=response, tasks=plan_tasks, conflicts=conflicts,
                created_by=str(kwargs.get('actor_id') or 'operator'),
            )
        self._record(scope, source, {'message': kwargs['message'], 'response': response,
                                    'provider': advice.get('provider'), 'usage': advice.get('usage', {})})
        return response

    def dashboard(self, context: Any) -> dict[str, Any]:
        snapshot = self._db().dashboard_snapshot(context)
        products = [{**p, 'state': 'observed' if p.get('observed') else 'unknown',
                     'last_observed': (p.get('observed') or {}).get('observed_at')} for p in snapshot['products']]
        cases, tasks = snapshot['cases'], snapshot['tasks']
        evidence = []
        for e in snapshot['evidences']:
            meta = {k: v for k, v in (e.get('metadata') or {}).items() if k != 'content_base64'}
            access = 'quarantined' if e.get('status') == 'quarantined' else 'available'
            evidence.append({**e, 'metadata': meta, 'source': e['source_type'], 'title': e['source_ref'],
                             'revision': str(e['version']), 'access': access,
                             'excerpt': json.dumps(meta, ensure_ascii=False)[:3000]})
        now = datetime.now(timezone.utc).isoformat()
        metrics = [{'id': key, 'label': label, 'value': value, 'unit': 'registros', 'state': 'ready',
                    'period': 'Estado atual', 'updated_at': now, 'source': 'PostgreSQL Team Amazon',
                    'definition': 'Contagem dos registros persistidos no contexto autorizado.'}
                   for key, label, value in [('products', 'Produtos cadastrados', len(products)),
                                             ('cases', 'Casos registrados', len(cases)), ('tasks', 'Tarefas registradas', len(tasks))]]
        metrics.append({'id': 'sessions', 'label': 'Sessões Amazon', 'value': None, 'unit': 'sessões',
                        'state': 'empty', 'period': 'Não disponível', 'source': None,
                        'definition': 'Visitas dependem de relatório Amazon autorizado; não são inferidas do catálogo.'})
        reports = [e for e in snapshot['evidences'] if e['source_type'] == 'manual:business_report']
        if reports:
            report = max(reports, key=lambda e: e['collected_at'])
            rows = report['metadata']['rows']
            period = report['metadata']['period']
            for field, label in [('sessions', 'Sessões Amazon'), ('page_views', 'Visualizações de página'), ('orders', 'Pedidos')]:
                present = [r[field] for r in rows if field in r]
                metrics = [m for m in metrics if m['id'] != field]
                metrics.append({'id': field, 'label': label, 'value': sum(present) if present else None,
                    'unit': field, 'state': 'ready' if len(present) == len(rows) else 'partial' if present else 'empty',
                    'period': period['start'] + ' a ' + period['end'], 'source': report['source_ref'],
                    'updated_at': report['collected_at'], 'coverage': f'{len(present)}/{len(rows)} linhas do arquivo',
                    'definition': 'Soma das linhas com valor no relatório normalizado mais recente; não inclui outros arquivos.'})
        product_names = {p['id']: p['name'] for p in products}
        return {'metrics': metrics, 'products': products, 'cases': cases, 'tasks': tasks,
                'proposals': [{**p, 'after': p['payload'].get('draft', p['payload']),
                               'before': {'title': product_names[p['offer_ref']]} if p['offer_ref'] in product_names else {},
                               'payload_hash': proposal_hash(p['payload']), 'can_decide': False}
                              for p in snapshot['proposals']], 'evidence': evidence, 'generated_at': now}

    def preview_report(self, context: Any, csv_text: str) -> dict:
        parsed = parse_business_report(csv_text)
        duplicate = next((e for e in self._db().list_evidences(context) if e['checksum'] == parsed['checksum']), None)
        return {'status': 'valid', 'rows_count': len(parsed['rows']), 'period': parsed['period'],
                'checksum': parsed['checksum'], 'warnings': parsed['warnings'], 'duplicate': bool(duplicate),
                'preview_rows': json.loads(json.dumps(parsed['rows'][:10], default=str))}

    def import_report(self, context: Any, csv_text: str, name: str, expected_checksum: str | None = None) -> dict:
        parsed = parse_business_report(csv_text)
        if expected_checksum is not None and expected_checksum != parsed['checksum']:
            raise DomainError('conflict', 'O arquivo mudou após a prévia. Valide novamente antes de importar.')
        duplicate = next((e for e in self._db().list_evidences(context) if e['checksum'] == parsed['checksum']), None)
        if duplicate:
            return {'status': 'duplicate', 'evidence_id': duplicate['id'], 'rows_count': len(parsed['rows']),
                    'accepted_count': 0, 'duplicate': True, 'period': parsed['period'], 'warnings': parsed['warnings'], 'checksum': parsed['checksum']}
        rows = [{key: (str(value) if key == 'revenue' else int(value)) if key in
                  {'sessions', 'page_views', 'orders', 'units_ordered', 'revenue'} else value
                 for key, value in row.items()} for row in parsed['rows']]
        metadata = {**parsed, 'rows': rows, 'format': 'normalized_business_csv'}
        now = datetime.now(timezone.utc)
        evidence = self._db().create_evidence(context, source_type='manual:business_report', source_ref=name,
            checksum=parsed['checksum'], classification='business_report', observed_at=now, collected_at=now, metadata=metadata)
        if hasattr(self._db(), 'record_metric_series'):
            period_meta = parsed.get('period') or {}
            p_start = str(period_meta.get('start') or now.date().isoformat())
            p_end = str(period_meta.get('end') or now.date().isoformat())
            for metric_key in ('sessions', 'page_views', 'orders', 'revenue'):
                vals = [Decimal(str(r[metric_key])) for r in rows if r.get(metric_key) is not None]
                if vals:
                    self._db().record_metric_series(
                        context, metric_name=metric_key, period_start=p_start, period_end=p_end,
                        value=sum(vals), currency=getattr(context, 'currency', 'USD') if metric_key == 'revenue' else None,
                        coverage='observed', evidence_id=evidence['id'], metadata={'source_ref': name, 'rows': len(vals)},
                    )
        return {'status': 'imported', 'evidence_id': evidence['id'], 'rows_count': len(rows), 'accepted_count': len(rows), 'duplicate': False,
                'period': parsed['period'], 'warnings': parsed['warnings'], 'checksum': parsed['checksum']}

    def upload_evidence(self, context: Any, *, filename: str, content_type: str, content_base64: str,
                        classification: str = 'document', source_ref: str | None = None,
                        case_id: str | None = None, actor_id: str,
                        idempotency_key: str | None = None) -> dict[str, Any]:
        allowed = EvidenceStore.ALLOWED_TYPES | {'text/plain'}
        if content_type not in allowed:
            raise DomainError('evidence_rejected', 'Tipo de arquivo não permitido para evidência.')
        clean_name = Path(filename or '').name.strip()
        if not clean_name or clean_name in {'.', '..'} or any(ord(ch) < 32 for ch in clean_name):
            raise DomainError('evidence_rejected', 'Nome de arquivo inválido.')
        try:
            raw = base64.b64decode(content_base64, validate=True)
        except Exception:
            raise DomainError('evidence_rejected', 'Conteúdo base64 inválido.') from None
        if not raw or len(raw) > 512 * 1024:
            raise DomainError('evidence_rejected', 'O anexo deve ter entre 1 byte e 512 KB.')
        if case_id is not None:
            case = self.get_case(context, case_id)
            if not case:
                raise DomainError('parent_context_denied', 'Caso não pertence ao contexto autorizado.')
        scan = QuarantinedArtifactStore().scan_and_store(
            context_key=f"{context.operation_id}:{context.account_id}:{context.marketplace_id}",
            filename=clean_name,
            content=raw,
        )
        checksum = scan['sha256']
        canonical_b64 = base64.b64encode(raw).decode('ascii')
        now = datetime.now(timezone.utc)
        metadata: dict[str, Any] = {
            'filename': clean_name,
            'content_type': content_type,
            'size_bytes': len(raw),
            'uploaded_by': actor_id,
            'content_base64': canonical_b64,
            'object_key': scan['object_key'],
            'av_mode': scan['av_mode'],
            'quarantined': scan['quarantined'],
            'quarantine_reason': scan['quarantine_reason'],
        }
        if scan['quarantined']:
            raise DomainError('evidence_quarantined', f"Arquivo bloqueado pelo verificador: {scan['quarantine_reason']}.")
        if case_id is not None:
            metadata['case_id'] = case_id
        ev = self._db().create_evidence(
            context,
            source_type=f'upload:{content_type}',
            source_ref=source_ref or clean_name,
            checksum=checksum,
            classification=classification,
            observed_at=now,
            collected_at=now,
            metadata=metadata,
            idempotency_key=idempotency_key,
        )
        safe_meta = {k: v for k, v in (ev.get('metadata') or {}).items() if k != 'content_base64'}
        return {**ev, 'metadata': safe_meta, 'size_bytes': len(raw), 'content_type': content_type, 'filename': clean_name}

    def download_evidence(self, context: Any, evidence_id: str) -> tuple[bytes, str, str, str]:
        item = next((e for e in self._db().list_evidences(context) if str(e.get('id')) == str(evidence_id)), None)
        if not item:
            raise DomainError('evidence_not_found', 'Evidência não encontrada no contexto autorizado.')
        meta = item.get('metadata') or {}
        if item.get('status') == 'quarantined' or meta.get('quarantined') is True:
            raise DomainError('evidence_quarantined', 'Evidência em quarentena não pode ser baixada.')
        b64 = meta.get('content_base64')
        if not isinstance(b64, str) or not b64:
            raise DomainError('evidence_content_not_found', 'Evidência não possui arquivo anexado para download.')
        raw = base64.b64decode(b64)
        content_type = str(meta.get('content_type') or 'application/octet-stream')
        filename = Path(str(meta.get('filename') or item.get('source_ref') or f'{evidence_id}.bin')).name
        return raw, content_type, filename, str(item.get('checksum') or '')

    def _record(self, context: Any, source: str, payload: Mapping[str, Any],
                *, idempotency_key: str | None = None) -> dict:
        now = datetime.now(timezone.utc)
        checksum = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
        return self._db().create_evidence(context, source_type=source, source_ref=source,
            checksum=checksum, classification='observation', observed_at=now, collected_at=now,
            metadata=payload, idempotency_key=idempotency_key)

    def diagnose_product(self, context: Any, product_id: str, objective: str, command_id: str) -> dict:
        product = self.get_product(context, product_id)
        observed = product.get('observed') or {}
        summaries = observed.get('summaries', [])
        statuses = {s for item in summaries for s in item.get('status', [])}
        facts, hypotheses, missing, actions = [], [], [], []
        if summaries:
            facts.append('A Amazon retornou DISCOVERABLE para este listing.' if 'DISCOVERABLE' in statuses
                         else 'O snapshot da Amazon não contém o status DISCOVERABLE; investigar elegibilidade de exibição.')
            if 'BUYABLE' not in statuses:
                facts.append('O snapshot não contém BUYABLE; a causa ainda precisa ser verificada.')
                actions.append('Verificar disponibilidade, preço e condições da oferta na Amazon.')
        else:
            missing.append('Snapshot recente do listing Amazon.')
        for issue in observed.get('issues', []):
            facts.append(f"Amazon {issue.get('severity', 'ISSUE')} {issue.get('code', '')}: {issue.get('message', '')}")
            actions.append('Revisar apontamento Amazon ' + str(issue.get('code', '')) + ' usando a mensagem e os atributos do produto.')
        reports = [e for e in self._db().list_evidences(context) if e['source_type'] == 'manual:business_report']
        rows = []
        if reports:
            latest = max(reports, key=lambda e: e['collected_at'])
            rows = [r for r in latest['metadata']['rows'] if r['sku'] == product.get('sku') and 'sessions' in r]
            if rows:
                facts.append(f"O relatório importado informa {sum(r['sessions'] for r in rows)} sessões para este SKU no período informado.")
        missing.extend((['Impressões e termos de busca por período.'] if rows else ['Relatório de sessões/impressões por período.'])
                       + ['Histórico de preço, estoque e entrega.'])
        if hasattr(self._db(), 'list_knowledge_rules'):
            for rule in self.list_knowledge_rules(context, latest_only=True):
                if rule.get('status') in {'reviewed', 'draft'}:
                    facts.append(f"Regra {rule['rule_ref']} ({rule['source_kind']}, {rule['status']}): {rule['summary']}")
                elif rule.get('status') in {'stale', 'conflicting'}:
                    missing.append(f"Revalidar regra {rule['rule_ref']} ({rule['status']}).")
        hypotheses.append('Baixa exposição pode depender de demanda, relevância e competitividade; o snapshot não prova causalidade.')
        case = self.create_case(context, report=objective or 'Investigar visibilidade do produto',
            hypothesis='; '.join(hypotheses), idempotency_key='diagnostic:' + command_id)
        current_case = self.get_case(context, case['id'])
        if current_case['status'] == 'detected':
            self._db().update_case(context, case['id'], status='waiting_information', expected_version=current_case['version'])
        evidence = self._record(context, 'diagnostic:' + product_id, {'product_id': product_id, 'case_id': case['id'], 'facts': facts, 'missing_data': missing})
        actions.extend('Obter ' + item for item in missing)
        tasks = self._db().ensure_tasks(context, case_id=case['id'], tasks=[
                    {'id': str(uuid5(NAMESPACE_URL, case['id'] + ':' + str(i))), 'title': action, 'assignee': 'operator',
                     'criterion': 'Registrar evidência verificável antes de concluir.'} for i, action in enumerate(actions)])
        return {'status': 'waiting_data', 'case_id': case['id'], 'facts': facts, 'hypotheses': hypotheses,
                'missing_data': missing, 'tasks': tasks, 'proposals': [], 'evidence': [evidence],
                'message': 'Diagnóstico e tarefas persistidos. Dados de tráfego ainda são necessários.'}

    def import_amazon(self, context: Any, restart: bool = False) -> dict:
        with self._sync_lock:
            return self._import_amazon_locked(context, restart)

    def preview_amazon_import(self, context: Any, restart: bool = False) -> dict[str, Any]:
        """Preview one Listings Items page without changing DB state."""
        if not isinstance(restart, bool):
            raise DomainError('restart_invalid', 'O parâmetro restart deve ser booleano.')
        settings = AmazonSettings.from_env(self._amazon_runtime_env())
        if context.account_id != settings.seller_id or context.marketplace_id != settings.marketplace_id:
            raise DomainError('amazon_context_mismatch', 'A conta Amazon não corresponde ao contexto autorizado.')
        try:
            marketplace_defaults(context.marketplace_id)
        except UnknownMarketplace:
            raise DomainError('unsupported_marketplace', 'O marketplace não possui contrato local validado.') from None
        checkpoint = self._db().get_checkpoint(context, 'amazon:listings')
        cursor = checkpoint.get('next_token') if checkpoint and not restart and checkpoint.get('status') in {'partial', 'failed'} else None
        client = AmazonReadClient(settings)
        try:
            page = client.search_listings(page_token=cursor)
        finally:
            client.close()
        _validate_import_page(page, settings.marketplace_id)
        existing = {p.get('sku'): p for p in self._db().list_products(context, include_archived=True)}
        new_count = 0
        update_count = 0
        conflicts: list[dict[str, Any]] = []
        for item in page['items']:
            summary = (item.get('summaries') or [{}])[0]
            sku = str(item.get('sku') or '')
            asin = summary.get('asin')
            previous = existing.get(sku)
            if previous is None:
                new_count += 1
            elif previous.get('asin') and asin and previous.get('asin') != asin:
                if len(conflicts) < 50:
                    conflicts.append({'sku': sku, 'existing_asin': str(previous.get('asin')), 'amazon_asin': str(asin)})
            else:
                update_count += 1
        pagination = page.get('pagination') or {}
        return {
            'status': 'preview', 'items_seen': len(page['items']), 'new_count': new_count,
            'update_count': update_count, 'conflict_count': len(conflicts), 'conflicts': conflicts,
            'has_more': bool(pagination.get('nextToken')), 'external_mutation': False,
        }

    def _import_amazon_locked(self, context: Any, restart: bool) -> dict:
        if not isinstance(restart, bool):
            raise DomainError('restart_invalid', 'O parâmetro restart deve ser booleano.')
        settings = AmazonSettings.from_env(self._amazon_runtime_env())
        if context.account_id != settings.seller_id or context.marketplace_id != settings.marketplace_id:
            raise DomainError('amazon_context_mismatch', 'A conta Amazon não corresponde ao contexto autorizado.')
        try:
            marketplace_defaults(context.marketplace_id)
        except UnknownMarketplace:
            raise DomainError('unsupported_marketplace', 'O marketplace não possui contrato local validado.') from None
        provider = 'amazon:listings'
        checkpoint = self._db().get_checkpoint(context, provider)
        cursor = checkpoint.get('next_token') if checkpoint and not restart and checkpoint['status'] in {'partial', 'failed'} else None
        items_seen = checkpoint['items_seen'] if checkpoint and cursor else 0
        client = AmazonReadClient(settings)
        try:
            page = client.search_listings(page_token=cursor)
        except AmazonReadError as exc:
            self._db().save_checkpoint(context, provider, next_token=cursor, status='failed', items_seen=items_seen, last_error_code=exc.code)
            raise
        finally:
            client.close()
        try:
            _validate_import_page(page, settings.marketplace_id)
            products = []
            for item in page['items']:
                summaries = item.get('summaries')
                if (not item.get('sku') or not isinstance(summaries, list) or not summaries
                        or any(s.get('marketplaceId') != settings.marketplace_id for s in summaries)):
                    raise DomainError('amazon_identity_mismatch', 'A resposta Amazon possui identidade incompatível.')
            existing = {p.get('sku'): p for p in self._db().list_products(context, include_archived=True)}
            for item in page['items']:
                sku = item.get('sku')
                summaries = item.get('summaries')
                if (not sku or not isinstance(summaries, list) or not summaries
                        or any(s.get('marketplaceId') != settings.marketplace_id for s in summaries)):
                    raise DomainError('amazon_identity_mismatch', 'A resposta Amazon possui identidade incompatível.')
                summary = summaries[0] if summaries else {}
                asin = summary.get('asin')
                if asin is not None and (not isinstance(asin, str) or not asin.strip()):
                    raise DomainError('amazon_identity_mismatch', 'A resposta Amazon possui identidade incompatível.')
                name = summary.get('itemName') or sku
                observed = {**item, 'observed_at': datetime.now(timezone.utc).isoformat(), 'source': 'amazon_sp_api'}
                if sku in existing:
                    previous = existing[sku]
                    if previous.get('asin') and asin and previous['asin'] != asin:
                        raise DomainError('asin_sku_mismatch', 'O ASIN retornado não corresponde ao SKU persistido.')
                    product = self._db().update_product(context, previous['id'], expected_version=previous['version'],
                        name=name, asin=asin, observed=observed)
                else:
                    product = self.create_product(context, name=name, asin=asin, sku=sku, observed=observed,
                        idempotency_key='amazon-sku:' + sku)
                products.append(product)
            page_hash = hashlib.sha256(json.dumps(page['items'], sort_keys=True, default=str).encode()).hexdigest()
            cursor_hash = hashlib.sha256((cursor or 'initial').encode()).hexdigest()
            self._record(context, 'amazon:listings-items',
                         {'items': page['items'], 'marketplace_id': settings.marketplace_id},
                         idempotency_key=f'amazon-import:{cursor_hash}:{page_hash}')
            pagination = page.get('pagination') or {}
            next_token = pagination.get('nextToken')
            if cursor is not None and next_token == cursor:
                raise DomainError('amazon_cursor_not_advanced', 'A paginação Amazon não avançou o cursor.')
            more = bool(next_token)
            self._db().save_checkpoint(context, provider, next_token=next_token,
                status='partial' if more else 'completed', items_seen=items_seen + len(products))
            return {'status': 'partial' if more else 'completed', 'imported_count': len(products), 'products': products,
                    'message': 'Página importada da Amazon.' + (' Há mais páginas a importar.' if more else ''), 'has_more': more}
        except Exception as exc:
            self._db().save_checkpoint(context, provider, next_token=cursor, status='failed',
                                       items_seen=items_seen, last_error_code=getattr(exc, 'code', 'amazon_import_failed'))
            raise

    def economics(self, context: Any, product_id: str) -> dict:
        self.get_product(context, product_id)
        records = [e for e in self._db().list_evidences(context)
                   if e['source_type'] == 'operator:economics' and e['metadata'].get('product_id') == product_id]
        if not records:
            raise DomainError('economics_not_found', 'Nenhuma estimativa registrada para este produto.')
        latest = max(records, key=lambda e: e['collected_at'])
        return {'status': 'estimated', 'evidence_id': latest['id'], **latest['metadata']}

    def estimate_economics(self, context: Any, product_id: str, inputs: EconomicInputs, actor: str) -> dict:
        self.get_product(context, product_id)
        if inputs.currency != context.currency:
            raise DomainError('currency_mismatch', 'A moeda informada difere do marketplace. Conversão automática não é aplicada.')
        result = calculate_economics(inputs)
        result['warnings'] = ['Estimativa somente dos custos declarados por unidade; custos omitidos ou incorretos alteram o resultado.',
                              'Não representa lucro, margem confirmada nem autorização para iniciar Ads.']
        prior = [e for e in self._db().list_evidences(context)
                 if e['source_type'] == 'operator:economics' and e['metadata'].get('product_id') == product_id]
        economic_version = max((int(e['metadata'].get('economic_version', 0)) for e in prior), default=0) + 1
        if inputs.missing_costs:
            result['status'] = 'estimated'
            result['missing_costs'] = list(inputs.missing_costs)
            result['warnings'].append('Custos ausentes foram identificados explicitamente; o cálculo não representa margem completa.')
        payload = {'product_id': product_id, 'economic_version': economic_version,
                   'inputs': inputs.model_dump(mode='json'), 'result': result,
                   'declared_by': actor, 'source_kind': 'operator_declared'}
        evidence = self._record(context, 'operator:economics', payload)
        return {'status': 'estimated', 'evidence_id': evidence['id'], **payload}

    def pricing_scenarios(self, context: Any, product_id: str, *, scenarios: list[Mapping[str, Any]],
                          evidence_refs: list[str], logistics_options: list[Mapping[str, Any]],
                          personalization_required: bool, actor: str,
                          idempotency_key: str | None = None) -> dict[str, Any]:
        """Compare declared price/logistics alternatives without dispatching them."""
        self.get_product(context, product_id)
        records = [e for e in self._db().list_evidences(context)
                   if e['source_type'] == 'operator:economics' and e['metadata'].get('product_id') == product_id]
        if not records:
            raise DomainError('economics_not_found', 'Nenhuma estimativa registrada para este produto.')
        latest = max(records, key=lambda e: e['collected_at'])
        refs = list(dict.fromkeys(evidence_refs or [str(latest['id'])]))
        available = {str(item['id']) for item in self._db().list_evidences(context)}
        if any(ref not in available for ref in refs) or str(latest['id']) not in refs:
            raise DomainError('evidence_scope_denied', 'A simulação exige evidência de custos do contexto autorizado.')
        try:
            pricing = simulate_price_scenarios(latest['metadata']['inputs'], scenarios,
                                               cost_version=str(latest['metadata'].get('economic_version', latest['id'])),
                                               evidence_refs=refs)
            logistics = compare_logistics(logistics_options, personalization_required=personalization_required) if logistics_options else None
        except PricingScenarioError as exc:
            raise DomainError('pricing_scenario_invalid', 'Cenário de preço inválido.') from exc
        except OfferReadinessError as exc:
            raise DomainError('logistics_scenario_invalid', 'Cenário logístico inválido.') from exc
        payload = json.loads(json.dumps({'product_id': product_id, 'pricing': pricing, 'logistics': logistics,
                   'cost_evidence_id': str(latest['id']), 'evidence_refs': refs,
                   'declared_by': actor, 'external_mutation': False}, default=str))
        evidence = self._record(context, 'operator:pricing-scenarios', payload)
        return {**payload, 'evidence_id': evidence['id']}

    def prepare_commercial_change(self, context: Any, product_id: str, *, proposed_price: Any,
                                  effective_from: str, effective_until: str,
                                  verification_plan: list[str], actor: str,
                                  expected_economic_version: int | None = None,
                                  idempotency_key: str | None = None) -> dict[str, Any]:
        """Prepare a reviewable price change; it never publishes externally."""
        self.get_product(context, product_id)
        try:
            start = datetime.strptime(effective_from, '%Y-%m-%d').date()
            end = datetime.strptime(effective_until, '%Y-%m-%d').date()
        except (TypeError, ValueError):
            raise DomainError('commercial_period_invalid', 'A vigência deve usar datas ISO.') from None
        if end < start:
            raise DomainError('commercial_period_invalid', 'A vigência final não pode preceder a inicial.')
        if not isinstance(verification_plan, list) or not verification_plan or any(not isinstance(item, str) or not item.strip() for item in verification_plan):
            raise DomainError('verification_plan_required', 'O plano de conferência é obrigatório.')
        records = [e for e in self._db().list_evidences(context)
                   if e['source_type'] == 'operator:economics' and e['metadata'].get('product_id') == product_id]
        if not records:
            raise DomainError('economics_not_found', 'Nenhuma estimativa registrada para este produto.')
        latest = max(records, key=lambda e: e['collected_at'])
        metadata = latest['metadata']
        economic_version = int(metadata.get('economic_version', 0))
        if expected_economic_version is not None and expected_economic_version != economic_version:
            raise ConflictError('O modelo de custo mudou; recarregue antes de preparar a alteração.')
        try:
            inputs = EconomicInputs.model_validate(metadata['inputs'])
        except Exception:
            raise DomainError('economics_invalid', 'O modelo de custo não pode ser revalidado.') from None
        stale = inputs.valid_until is None or inputs.valid_until < datetime.now(timezone.utc).date()
        base = calculate_economics(inputs)
        payload: dict[str, Any] = {'product_id': product_id, 'economic_version': economic_version,
                                   'cost_evidence_id': str(latest['id']), 'effective_from': start.isoformat(),
                                   'effective_until': end.isoformat(), 'verification_plan': list(dict.fromkeys(item.strip() for item in verification_plan)),
                                   'before': {'price': str(inputs.price), 'margin': base},
                                   'after': None, 'approval_required': True, 'external_mutation': False,
                                   'declared_by': actor}
        if stale:
            payload.update({'status': 'blocked', 'reason': 'cost_model_stale',
                            'revalidation_required': True, 'missing_data': ['valid_cost_model']})
        else:
            proposed = inputs.model_copy(update={'price': proposed_price})
            after = calculate_economics(proposed)
            payload.update({'status': 'ready_for_review', 'reason': None, 'revalidation_required': False,
                            'after': {'price': str(proposed.price), 'margin': after}, 'missing_data': []})
        safe_payload = json.loads(json.dumps(payload, default=str))
        now = datetime.now(timezone.utc)
        checksum = hashlib.sha256(json.dumps(safe_payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
        evidence = self._db().create_evidence(context, source_type='operator:commercial-change',
            source_ref='operator:commercial-change', checksum=checksum, classification='proposal',
            observed_at=now, collected_at=now, metadata=safe_payload, idempotency_key=idempotency_key)
        return {**safe_payload, 'evidence_id': evidence['id']}

    def listing_draft(self, context: Any, product_id: str, key: str, attributes: Mapping[str, Any] | None = None) -> dict:
        with self._generation_lock:
            return self._listing_draft_locked(context, product_id, key, attributes=attributes)

    def category_requirements(self, context: Any, product_id: str) -> dict:
        product = self.get_product(context, product_id)
        settings = AmazonSettings.from_env(self._amazon_runtime_env())
        if context.account_id != settings.seller_id or context.marketplace_id != settings.marketplace_id:
            raise DomainError('amazon_context_mismatch', 'Contexto Amazon incompatível.')
        if not product.get('sku'):
            raise DomainError('sku_required', 'Informe o SKU para consultar a categoria do listing existente.')
        reader = AmazonReadClient(settings)
        try:
            listing = reader.get_listing(product['sku'])
            _ensure_listing_identity(product, listing)
            product_type = next((summary.get('productType').strip()
                                 for summary in listing.get('summaries', [])
                                 if isinstance(summary, Mapping)
                                 and isinstance(summary.get('productType'), str)
                                 and summary.get('productType').strip()), None)
            if not product_type:
                raise DomainError('product_type_missing', 'A Amazon não retornou o tipo de produto deste listing.')
            attributes = listing.get('attributes')
            if attributes is not None and not isinstance(attributes, Mapping):
                raise DomainError('amazon_listing_invalid_attributes',
                                  'A Amazon retornou atributos de listing em formato inválido.')
            definition = get_product_type_definition(settings, product_type,
                locale=_listing_language(context), read_client=reader)
        finally:
            reader.close()
        evidence = self._record(context, 'amazon:product-type-definition:' + product_type, definition)
        attributes = listing.get('attributes') or {}
        required = definition['required_fields']
        return {'status': 'requirements_available', 'product_id': product_id, 'product_type': product_type,
                'required_fields': required, 'missing_fields': [field for field in required if field not in attributes or _missing_required_attribute(attributes[field])],
                'schema_version': definition['schema_version'], 'evidence_id': evidence['id'],
                'checked_at': datetime.now(timezone.utc).isoformat(), 'validation_scope': 'top_level_required_fields',
                'warnings': ['A lista cobre obrigatoriedade no nível principal. Condições, variações e validação completa de payload ainda exigem revisão do schema.']}

    def _listing_draft_locked(self, context: Any, product_id: str, key: str, *, attributes: Mapping[str, Any] | None = None) -> dict:
        product = self.get_product(context, product_id)
        cached = next((p['payload'] for p in self.list_proposals(context)
                       if p['payload'].get('request_key') == key and p['offer_ref'] == product_id), None)
        if cached:
            return cached
        # Keep caller-supplied schema values separate until after the observed
        # Amazon listing is loaded. Otherwise a listing read would silently
        # discard values the operator just entered in the dynamic PTD form.
        requested_attributes = dict(attributes or {})
        attributes = product.get('attributes') or {}
        if product.get('sku'):
            settings = AmazonSettings.from_env(self._amazon_runtime_env())
            if context.account_id != settings.seller_id or context.marketplace_id != settings.marketplace_id:
                raise DomainError('amazon_context_mismatch', 'Contexto Amazon incompatível.')
            client = AmazonReadClient(settings)
            try:
                listing = client.get_listing(product['sku'])
                _ensure_listing_identity(product, listing)
                attributes = listing.get('attributes', attributes)
            finally:
                client.close()
        if attributes:
            attributes = {str(name): value for name, value in attributes.items() if isinstance(name, str) and name.strip()}
        attributes = {**(product.get('attributes') or {}), **(attributes or {}), **requested_attributes}
        llm_env = self._llm_runtime_env()
        result = generate_listing({**product, 'attributes': attributes}, api_key=llm_env.get('OPENAI_API_KEY', ''),
                                  model=llm_env.get('OPENAI_MODEL', 'gpt-4.1-mini'),
                                  language=_listing_language(context))
        result['request_key'] = key
        case = self.create_case(context, report='Preparar listing: ' + product['name'], hypothesis='Rascunho editorial exige revisão de categoria e fatos.',
                                idempotency_key='listing-case:' + key)
        self._db().create_proposal(context, case_id=case['id'], offer_ref=product_id, revision=1, payload=result,
                                  idempotency_key='listing-draft:' + key)
        return result

    # --- GAP-05: Persistent Agent Jobs + Automatic Usage Ledger ---
    def list_agent_jobs(self, context: Any, *, status: str | None = None, case_id: str | None = None) -> list[dict[str, Any]]:
        if not hasattr(self._db(), 'list_agent_jobs'):
            return []
        return self._db().list_agent_jobs(context, status=status, case_id=case_id)

    def claim_next_agent_job(self, context: Any) -> dict[str, Any] | None:
        """Claim one queued job atomically for a background worker."""
        claim = getattr(self._db(), 'claim_next_agent_job', None)
        if callable(claim):
            return claim(context)
        # Lightweight adapters used by local/browser verification do not have
        # SQL row locks; retain their deterministic single-process behavior.
        jobs = self.list_agent_jobs(context, status='queued')
        return jobs[0] if jobs else None

    def mark_agent_job_failed(self, context: Any, job_id: str, *, error: Mapping[str, Any]) -> dict[str, Any] | None:
        """Fail a claimed job without allowing one specialist exception to stop the daemon."""
        job = self._db().get_agent_job(context, job_id)
        if not job or job.get('status') in {'completed', 'cancelled', 'failed'}:
            return job
        return self._db().update_agent_job(
            context, job_id, expected_version=int(job['version']), status='failed',
            error=dict(error), completed=True,
        )

    def enqueue_agent_job(self, context: Any, *, specialty: str, payload: Mapping[str, Any],
                          case_id: str | None = None, task_id: str | None = None,
                          agent_version: str = 'v1', idempotency_key: str | None = None) -> dict[str, Any]:
        clean = specialty.strip().lower()
        if clean not in _agents():
            raise DomainError('specialty_not_found', 'Especialidade de agente não registrada.')
        currency = getattr(context, 'currency', None) or (context.get('currency') if isinstance(context, Mapping) else None) or 'USD'
        if currency not in {'USD', 'BRL'}:
            currency = 'USD'
        return self._db().enqueue_agent_job(
            context, specialty=clean, payload=payload, case_id=case_id, task_id=task_id,
            agent_version=agent_version, currency=currency, idempotency_key=idempotency_key,
        )

    def _build_tool_gateway(self, context: Any, scope: ContextScope) -> ToolGateway:
        gateway = ToolGateway()
        def provider_vault() -> SecretVaultProvider:
            return SecretVaultProvider()

        def assert_provider_scope(vault: SecretVaultProvider, account_id: str, marketplace_id: str) -> None:
            # A worker may serve several persisted contexts.  Never let an
            # environment/Vault credential for one seller be used for another
            # context merely because the tool arguments passed scope checks.
            if str(vault.resolve("AMAZON_SP_API_SELLER_ID")) != str(account_id):
                raise DomainError("provider_account_scope_mismatch", "Credencial SP-API não pertence à conta do contexto.")
            if str(vault.resolve("AMAZON_MARKETPLACE_ID")) != str(marketplace_id):
                raise DomainError("provider_marketplace_scope_mismatch", "Credencial SP-API não pertence ao marketplace do contexto.")

        def read_listing(*, account_id: str, marketplace_id: str, sku: str, **_kw: Any) -> dict[str, Any]:
            vault = provider_vault()
            assert_provider_scope(vault, account_id, marketplace_id)
            return AmazonReadClient(vault).get_listing(str(sku))

        def read_report_snapshot(*, account_id: str, marketplace_id: str, report_type: str | None = None, **_kw: Any) -> dict[str, Any]:
            vault = provider_vault()
            assert_provider_scope(vault, account_id, marketplace_id)
            return SpApiReportsClient(vault).fetch_latest_report_rows(
                marketplace_id=str(marketplace_id), report_type=report_type)

        def read_ads_campaigns(*, account_id: str, marketplace_id: str, **_kw: Any) -> dict[str, Any]:
            # Ads profiles are not seller IDs, but the requested marketplace is
            # still passed explicitly and all calls remain read-only.
            return AmazonAdsApiClient(provider_vault()).fetch_campaigns(
                marketplace_id=str(marketplace_id))

        def read_catalog_pricing(*, account_id: str, marketplace_id: str, asin: str, **_kw: Any) -> dict[str, Any]:
            vault = provider_vault()
            assert_provider_scope(vault, account_id, marketplace_id)
            client = SpApiCatalogPricingClient(vault)
            return {
                "asin": str(asin),
                "catalog": client.fetch_catalog_item(asin=str(asin), marketplace_id=str(marketplace_id)),
                "pricing": client.fetch_competitive_pricing(asin=str(asin), marketplace_id=str(marketplace_id)),
                "external_mutation": False,
            }

        def calculate_financials(*, price: Any, unit_cost: Any, fees: Any, shipping: Any,
                                 taxes: Any, packaging: Any, currency: str,
                                 observed_on: Any, valid_until: Any = None,
                                 missing_costs: Any = (), **_kw: Any) -> dict[str, Any]:
            return calculate_economics(EconomicInputs(
                price=price, unit_cost=unit_cost, fees=fees, shipping=shipping,
                taxes=taxes, packaging=packaging, currency=currency,
                observed_on=observed_on, valid_until=valid_until,
                missing_costs=tuple(missing_costs or ()),
            ))

        gateway.register(
            ToolSpec("sql_read_products", mode="read", required_fields=("account_id", "marketplace_id"),
                     allowed_specialties=()),
            lambda **_kw: {"products": self.list_products(context)[:25]},
        )
        gateway.register(
            ToolSpec("sql_read_evidences", mode="read", required_fields=("account_id", "marketplace_id"),
                     allowed_specialties=()),
            lambda **_kw: {"evidences_count": len(self._db().list_evidences(context))},
        )
        gateway.register(
            ToolSpec("inspect_catalog_quality", mode="read", required_fields=("account_id", "marketplace_id", "product_id"),
                     allowed_specialties=("catalog", "content", "intelligence")),
            lambda product_id, **_kw: self.inspect_product_catalog(context, product_id, {}),
        )
        # External provider tools are read-only by construction.  They are
        # registered in the gateway (rather than called directly by an agent)
        # so scope checks, specialty allowlists and audit records are applied
        # uniformly to SP-API and Ads observations.
        gateway.register(
            ToolSpec("amazon_read_listing", mode="read", required_fields=("account_id", "marketplace_id", "sku"),
                     allowed_specialties=("catalog", "content", "intelligence", "health")),
            read_listing,
        )
        gateway.register(
            ToolSpec("amazon_read_report_snapshot", mode="read", required_fields=("account_id", "marketplace_id"),
                     allowed_specialties=("market", "intelligence", "ads", "health")),
            read_report_snapshot,
        )
        gateway.register(
            ToolSpec("amazon_ads_read_campaigns", mode="read", required_fields=("account_id", "marketplace_id"),
                     allowed_specialties=("ads", "finance", "intelligence")),
            read_ads_campaigns,
        )
        gateway.register(
            ToolSpec("amazon_read_catalog_pricing", mode="read", required_fields=("account_id", "marketplace_id", "asin"),
                     allowed_specialties=("catalog", "market", "finance", "logistics", "intelligence")),
            read_catalog_pricing,
        )
        gateway.register(
            ToolSpec("calculate_economics", mode="read",
                     required_fields=("account_id", "marketplace_id", "price", "unit_cost", "fees",
                                      "shipping", "taxes", "packaging", "currency", "observed_on"),
                     allowed_specialties=("finance", "ads", "market")),
            calculate_financials,
        )
        return gateway

    def run_agent_job(self, context: Any, job_id: str, *, expected_version: int, actor_id: str) -> dict[str, Any]:
        job = self._db().get_agent_job(context, job_id)
        if not job:
            raise DomainError('agent_job_not_found', 'Job de agente não encontrado.')
        if int(job['version']) != expected_version:
            raise ConflictError('O job de agente mudou no servidor.')
        if job['status'] in {'completed', 'cancelled'}:
            raise DomainError('agent_job_terminal', 'Jobs finalizados ou cancelados não podem ser reexecutados.')
        pause = self._db().get_pause(context)
        if pause.get('status') != 'running':
            return self._db().update_agent_job(
                context, job_id, expected_version=expected_version, status='paused',
                error={'code': 'pause_barrier_active', 'message': 'Execução bloqueada por barreira de pausa ativa.'},
            )
        specialty = str(job['specialty']).lower()
        agent = _agents().get(specialty)
        if not agent:
            raise DomainError('specialty_not_found', 'Especialidade de agente não registrada.')
        running = job if job.get('status') == 'running' else self._db().update_agent_job(
            context, job_id, expected_version=expected_version, status='running', started=True,
        )
        scope = ContextScope(
            account_id=str(getattr(context, 'account_id', '') or context['account_id']),
            marketplace_id=str(getattr(context, 'marketplace_id', '') or context['marketplace_id']),
            operation_id=str(getattr(context, 'operation_id', '') or context['operation_id']),
        )
        gateway = self._build_tool_gateway(context, scope)
        registry = AgentRegistry()
        registry.register(AgentSpec(specialty=specialty, version=str(job.get('agent_version') or 'v1'),
                                    output_fields=('status', 'findings', 'missing_data')))
        executor = SessionExecutor(registry, gateway=gateway)
        run = executor.start(str(job.get('task_id') or job['id']), specialty, scope, limits=Limits(max_steps=8))
        raw_payload = dict(job.get('payload') or {})
        tool_ctx: dict[str, Any] = {}
        try:
            prod_res = gateway.call(
                ToolCall("sql_read_products", {"account_id": scope.account_id, "marketplace_id": scope.marketplace_id}, run.run_id, "read"),
                specialty=specialty, scope=scope,
            )
            tool_ctx["products_in_context"] = len(prod_res.get("products", []))
            ev_res = gateway.call(
                ToolCall("sql_read_evidences", {"account_id": scope.account_id, "marketplace_id": scope.marketplace_id}, run.run_id, "read"),
                specialty=specialty, scope=scope,
            )
            tool_ctx["evidences_in_context"] = ev_res.get("evidences_count", 0)
        except Exception:
            pass
        requested_tools = raw_payload.get("tool_calls") or []
        if not isinstance(requested_tools, list):
            requested_tools = []
        # Specialists get a bounded, read-only default tool plan.  Callers can
        # request additional tools, but they cannot opt out of the contextual
        # snapshot that grounds external-facing analysis.
        default_tool_names = {
            "market": "amazon_read_report_snapshot",
            "intelligence": "amazon_read_report_snapshot",
            "ads": "amazon_read_report_snapshot",
            "health": "amazon_read_report_snapshot",
        }
        default_tool = default_tool_names.get(specialty)
        if default_tool and not any(isinstance(item, Mapping) and str(item.get("name")) == default_tool for item in requested_tools):
            requested_tools = [*requested_tools, {"name": default_tool, "mode": "read", "args": {
                "account_id": scope.account_id, "marketplace_id": scope.marketplace_id,
            }}]
        if isinstance(raw_payload.get("sku"), str) and raw_payload.get("sku") and specialty in {"catalog", "content", "intelligence", "health"}:
            if not any(isinstance(item, Mapping) and str(item.get("name")) == "amazon_read_listing" for item in requested_tools):
                requested_tools = [*requested_tools, {"name": "amazon_read_listing", "mode": "read", "args": {
                    "account_id": scope.account_id, "marketplace_id": scope.marketplace_id, "sku": raw_payload["sku"],
                }}]
        if isinstance(raw_payload.get("asin"), str) and raw_payload.get("asin") and specialty in {"catalog", "market", "finance", "logistics", "intelligence"}:
            if not any(isinstance(item, Mapping) and str(item.get("name")) == "amazon_read_catalog_pricing" for item in requested_tools):
                requested_tools = [*requested_tools, {"name": "amazon_read_catalog_pricing", "mode": "read", "args": {
                    "account_id": scope.account_id, "marketplace_id": scope.marketplace_id, "asin": raw_payload["asin"],
                }}]
        for requested in requested_tools[:8]:
            if not isinstance(requested, Mapping):
                continue
            name = str(requested.get("name") or "").strip()
            args = requested.get("args") if isinstance(requested.get("args"), Mapping) else {}
            mode = str(requested.get("mode") or "read")
            if not name:
                continue
            call = ToolCall(name, dict(args), run.run_id, mode)
            try:
                output = gateway.call(call, specialty=specialty, scope=scope)
                tool_ctx.setdefault("requested_tools", []).append({"name": name, "status": "allowed", "output": output})
            except Exception as exc:
                tool_ctx.setdefault("requested_tools", []).append({"name": name, "status": "denied", "reason": str(exc)})
        payload = {**raw_payload, 'scope': scope.to_dict(), 'tool_context': tool_ctx}
        result = executor.execute(run.run_id, lambda _r: agent.analyze(payload))
        computed_cost: Decimal | None = None
        cost_status = 'unknown'
        llm_usage: dict[str, Any] = {}
        llm_error: str | None = None
        provider_status = 'deterministic'
        configured_provider = str(raw_payload.get('provider') or os.getenv('TEAM_AMAZON_AGENT_PROVIDER', '')).strip().lower()
        llm_requested = bool(raw_payload.get('use_llm')) or str(
            os.getenv('TEAM_AMAZON_AGENT_LLM_ENABLED', '')
        ).strip().lower() == 'true'
        provider = configured_provider or ('openai' if llm_requested else 'deterministic')
        # A blocked/failed local run is terminal for this iteration. Never
        # spend a paid provider call after the executor has denied work.
        if result.status in {'blocked', 'failed'}:
            provider_status = 'skipped_run_blocked'
            llm_error = 'agent_run_blocked'
        elif provider not in {'deterministic', 'openai'}:
            provider_status = 'unsupported_provider'
            llm_error = 'agent_provider_unsupported'
            provider = 'deterministic'
        llm_env = self._llm_runtime_env()
        if result.status in {'blocked', 'failed'}:
            # The executor already recorded the terminal reason above.
            pass
        elif provider == 'openai' and not llm_env.get('OPENAI_API_KEY', '').strip():
            provider_status = 'missing_credentials'
            llm_error = 'openai_credentials_missing'
        elif provider == 'openai':
            provider_status = 'configured'
            try:
                # Pass only the documented fact surface to the provider. Job
                # controls (use_llm/tool_calls) and arbitrary keys never enter
                # the prompt, while the specialist receives the actual product
                # facts and read-only observations gathered by the gateway.
                llm_fact_keys = {
                    'product', 'listing', 'metrics', 'inventory', 'offer', 'costs',
                    'financial', 'custom', 'ads', 'rules', 'evidence', 'evidence_refs',
                    'case', 'tasks', 'observed_at', 'period', 'currency', 'timezone',
                }
                llm_facts = {key: raw_payload[key] for key in llm_fact_keys if key in raw_payload}
                llm_facts.update({
                    'operation_id': scope.operation_id,
                    'account_id': scope.account_id,
                    'marketplace_id': scope.marketplace_id,
                    'specialty': specialty,
                    'tool_context': tool_ctx,
                })
                advice = advise_operation(llm_facts,
                                          str(raw_payload.get('objective') or f'Analisar {specialty}'),
                                          api_key=llm_env.get('OPENAI_API_KEY', ''), model=llm_env.get('OPENAI_MODEL', 'gpt-4.1-mini'))
                llm_usage = dict(advice.get('usage') or {})
                # Provider usage is not a price. Only estimate a monetary cost
                # when the operator configured both model rates explicitly;
                # otherwise the ledger stays honest and reports unknown cost.
                input_rate = os.getenv('TEAM_AMAZON_LLM_INPUT_USD_PER_1K', '').strip()
                output_rate = os.getenv('TEAM_AMAZON_LLM_OUTPUT_USD_PER_1K', '').strip()
                input_tokens = int(llm_usage.get('input_tokens') or 0)
                output_tokens = int(llm_usage.get('output_tokens') or 0)
                if input_rate and output_rate and (input_tokens > 0 or output_tokens > 0):
                    try:
                        computed_cost = (Decimal(input_rate) * Decimal(input_tokens) / Decimal('1000')
                                         + Decimal(output_rate) * Decimal(output_tokens) / Decimal('1000')).quantize(Decimal('0.000001'))
                        cost_status = 'estimated'
                    except (InvalidOperation, ValueError):
                        computed_cost = None
                        cost_status = 'unknown'
            except InterviewAIError as exc:
                # Provider failure must not strand a claimed job in running;
                # the deterministic specialist result remains auditable and
                # the usage ledger records unknown cost without fabricating it.
                llm_error = str(exc)
                provider_status = 'failed'
            else:
                provider_status = 'completed'
        result_dict = {**result.to_dict(),
                       # Persist the activated contract alongside the output
                       # so a job can be replayed/audited without consulting
                       # a later registry state.
                       'agent': {
                           'specialty': run.agent.specialty,
                           'version': run.agent.version,
                           'output_fields': list(run.agent.output_fields),
                           'tool_names': list(run.agent.tool_names),
                           'policy': deepcopy(dict(run.agent.policy)),
                       },
                       'tool_context': tool_ctx,
                       'tool_audit': gateway.audit, 'llm_usage': llm_usage,
                       'provider': provider, 'provider_status': provider_status,
                       **({'llm_error': llm_error} if llm_error else {})}
        usage = self.record_usage(
            context,
            task_id=str(job.get('task_id') or job['id']),
            agent_id=f"{specialty}@{run.agent.version}",
            units=Decimal(str(run.steps)),
            currency=str(job.get('currency') or 'USD'),
            cost=computed_cost,
            cost_status=cost_status,
            period=datetime.now(timezone.utc).strftime('%Y-%m'),
            metadata={'job_id': job['id'], 'actor_id': actor_id, 'cost_domain': 'ai', 'tool_calls': len(gateway.audit)},
            idempotency_key=f"agent-job-usage:{job['id']}:v{running['version']}",
        )
        return self._db().update_agent_job(
            context, job_id, expected_version=int(running['version']), status=result.status,
            steps=run.steps, cost=computed_cost, cost_status=cost_status, usage_event_id=usage['id'],
            result=result_dict, error=({'errors': result.errors} if result.errors else None),
            completed=True,
        )

    def cancel_agent_job(self, context: Any, job_id: str, *, expected_version: int) -> dict[str, Any]:
        job = self._db().get_agent_job(context, job_id)
        if not job:
            raise DomainError('agent_job_not_found', 'Job de agente não encontrado.')
        if job['status'] in {'completed', 'cancelled'}:
            raise DomainError('agent_job_terminal', 'Job já finalizado.')
        return self._db().update_agent_job(
            context, job_id, expected_version=expected_version, status='cancelled', completed=True,
        )

    # --- GAP-06: Dynamic DB Access Grants & Persistent Autonomy Rules ---
    def list_access_grants(self, context: Any) -> list[dict[str, Any]]:
        if not hasattr(self._db(), 'list_access_grants'):
            return []
        return self._db().list_access_grants(context)

    def create_access_grant(self, context: Any, *, user_id: str, display_name: str, role: str,
                            created_by: str, opaque_token: str | None = None) -> dict[str, Any]:
        clean_user = user_id.strip()
        if not clean_user:
            raise DomainError('user_id_required', 'O identificador do usuário é obrigatório.')
        token = (opaque_token or '').strip() or f"ta_{secrets.token_urlsafe(24)}"
        token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
        grant = self._db().create_access_grant(
            context, user_id=clean_user, display_name=display_name.strip() or clean_user,
            role=role, token_hash=token_hash, created_by=created_by,
        )
        return {**grant, 'issued_token_once': token}

    def revoke_access_grant(self, context: Any, grant_id: str, *, expected_version: int, revoked_by: str) -> dict[str, Any]:
        return self._db().revoke_access_grant(context, grant_id, expected_version=expected_version, revoked_by=revoked_by)

    def list_autonomy_rules(self, context: Any) -> list[dict[str, Any]]:
        if not hasattr(self._db(), 'list_autonomy_rules'):
            return []
        return self._db().list_autonomy_rules(context)

    def configure_autonomy_rule(self, context: Any, *, rule_ref: str, action_class: str,
                                min_amount: Decimal, max_amount: Decimal, currency: str,
                                created_by: str) -> dict[str, Any]:
        if max_amount < min_amount:
            raise DomainError('autonomy_range_invalid', 'O limite máximo deve ser maior ou igual ao mínimo.')
        return self._db().configure_autonomy_rule(
            context, rule_ref=rule_ref.strip(), action_class=action_class.strip(),
            min_amount=min_amount, max_amount=max_amount, currency=currency.upper(), created_by=created_by,
        )

    def simulate_autonomy_rule(self, context: Any, *, rule_ref: str, action_class: str, amount: Decimal) -> dict[str, Any]:
        rules = self.list_autonomy_rules(context)
        row = next((r for r in rules if r['rule_ref'] == rule_ref), None)
        if not row:
            return {'status': 'review', 'rule_ref': rule_ref, 'reason': 'rule_not_found', 'external_mutation': False}
        policy = AutonomyPolicy()
        scope_id = str(getattr(context, 'operation_id', '') or context['operation_id'])
        policy.configure(AutonomyRule(
            rule_id=row['rule_ref'],
            action_class=row['action_class'],
            scope_ids=frozenset({scope_id}),
            min_amount=float(row['min_amount']),
            max_amount=float(row['max_amount']),
            status=row['status'],
            revision=int(row['revision']),
        ))
        return {**policy.simulate(rule_ref, action_class=action_class, scope_id=scope_id, amount=float(amount)), 'external_mutation': False}

    def revoke_autonomy_rule(self, context: Any, rule_ref: str, *, expected_version: int) -> dict[str, Any]:
        return self._db().revoke_autonomy_rule(context, rule_ref, expected_version=expected_version)

    # --- GAP-12: Operational Posture, Incident Triage, Restore Gate & Retention Sweep ---
    def get_ops_posture(self, context: Any) -> dict[str, Any]:
        return assess_ops_posture(os.environ)

    def get_deployment_preflight(self, context: Any) -> dict[str, Any]:
        """Return redacted readiness, including Vault-resolved Amazon keys."""
        environment = {**os.environ, **self._amazon_runtime_env(), **self._llm_runtime_env()}
        return assess_environment(environment)

    def triage_and_record_incident(self, context: Any, *, event: Mapping[str, Any], access_allowed: bool, actor_id: str) -> dict[str, Any]:
        ctx_dict = {
            'operation_id': str(getattr(context, 'operation_id', '') or context['operation_id']),
            'account_id': str(getattr(context, 'account_id', '') or context['account_id']),
            'marketplace_id': str(getattr(context, 'marketplace_id', '') or context['marketplace_id']),
        }
        try:
            triaged = _triage_incident(event, context=ctx_dict, access_allowed=access_allowed)
        except IncidentOperationsError as exc:
            raise DomainError(exc.code, 'Dados de incidente inválidos.') from exc
        if access_allowed and hasattr(self._db(), 'record_ops_incident'):
            saved = self._db().record_ops_incident(context, incident=triaged, created_by=actor_id)
            return {**triaged, 'persisted_id': saved.get('id')}
        return triaged

    def list_ops_incidents(self, context: Any) -> list[dict[str, Any]]:
        if not hasattr(self._db(), 'list_ops_incidents'):
            return []
        return self._db().list_ops_incidents(context)

    def evaluate_restore_gate(self, context: Any, *, backup_ref: str, backup_status: str,
                              restore_status: str, external_state_known: bool,
                              audit_preserved: bool, actor_id: str) -> dict[str, Any]:
        try:
            gate = _assess_restore_gate(
                backup={'status': backup_status, 'ref': backup_ref},
                restore={'status': restore_status, 'audit_preserved': audit_preserved},
                external_state_known=external_state_known,
            )
        except IncidentOperationsError as exc:
            raise DomainError(exc.code, 'Parâmetros de restauração inválidos.') from exc
        if hasattr(self._db(), 'record_restore_gate'):
            saved = self._db().record_restore_gate(
                context, backup_ref=backup_ref, backup_status=backup_status, restore_status=restore_status,
                external_state_known=external_state_known, gate=gate, evaluated_by=actor_id,
            )
            return {**gate, 'persisted_id': saved.get('id'), 'backup_ref': backup_ref}
        return {**gate, 'backup_ref': backup_ref}

    def list_restore_gates(self, context: Any) -> list[dict[str, Any]]:
        if not hasattr(self._db(), 'list_restore_gates'):
            return []
        return self._db().list_restore_gates(context)

    def sweep_retention(self, context: Any, *, dry_run: bool = True) -> dict[str, Any]:
        if hasattr(self._db(), 'sweep_retention'):
            return {**self._db().sweep_retention(context, dry_run=dry_run), 'external_mutation': False}
        return {'dry_run': dry_run, 'expired_exports_found': 0, 'expired_exports_removed': 0,
                'audit_events_preserved': True, 'active_evidences_preserved': True, 'external_mutation': False}

    # --- GAP-14 / GAP-15: Read-Only Account Health (SPEC-27) & Programs/Support (SPEC-38) ---
    def assess_account_health(self, context: Any, *, facts: Mapping[str, Any]) -> dict[str, Any]:
        scoped = {
            **dict(facts),
            'account_id': str(getattr(context, 'account_id', '') or context['account_id']),
            'marketplace_id': str(getattr(context, 'marketplace_id', '') or context['marketplace_id']),
        }
        try:
            result = _assess_account_health(scoped)
        except AccountHealthError as exc:
            raise DomainError(exc.code, 'Dados de saúde da conta inválidos.') from exc
        ev = self._record(context, 'operator:account-health', result)
        return {**result, 'evidence_id': ev['id'], 'external_mutation': 'not_executed'}

    def assess_program_and_support(self, context: Any, *, assessment_id: str, program: str, need: str,
                                   availability: str, eligibility: str, evidence_refs: list[str],
                                   economics_ref: str | None = None, requirements: list[str] | None = None,
                                   support_recipient: str | None = None, support_channel: str | None = None,
                                   support_body: str | None = None) -> dict[str, Any]:
        account_id = str(getattr(context, 'account_id', '') or context['account_id'])
        marketplace_id = str(getattr(context, 'marketplace_id', '') or context['marketplace_id'])
        try:
            assessment = _assess_program(
                assessment_id=assessment_id, account_id=account_id, marketplace_id=marketplace_id,
                program=program, need=need, availability=availability, eligibility=eligibility,
                evidence_refs=evidence_refs, economics_ref=economics_ref, requirements=requirements,
                local_marketplace_id=marketplace_id,
            )
            support_dossier = None
            if support_body and support_recipient and support_channel and evidence_refs:
                support_dossier = _prepare_support_dossier(
                    case_id=assessment_id, account_id=account_id, marketplace_id=marketplace_id,
                    recipient=support_recipient, channel=support_channel, body=support_body,
                    evidence_refs=evidence_refs,
                )
        except ProgramSupportError as exc:
            raise DomainError(exc.code, 'Parâmetros de programa ou suporte inválidos.') from exc
        ev = self._record(context, 'operator:program-support', {'assessment': assessment, 'support_dossier': support_dossier})
        return {'assessment': assessment, 'support_dossier': support_dossier, 'evidence_id': ev['id'], 'external_mutation': 'not_executed'}

    def integration_capabilities_matrix(self, context: Any) -> dict[str, Any]:
        account_id = str(getattr(context, 'account_id', '') or context['account_id'])
        marketplace_id = str(getattr(context, 'marketplace_id', '') or context['marketplace_id'])
        try:
            marketplace_defaults(marketplace_id)
            amazon_settings = AmazonSettings.from_env(self._amazon_runtime_env())
            configured = (amazon_settings.seller_id == account_id
                          and amazon_settings.marketplace_id == marketplace_id)
        except (AmazonReadError, UnknownMarketplace):
            configured = False
        items = build_capabilities_matrix(
            account_id, marketplace_id, self._amazon_runtime_env(),
            listings_read_configured=configured,
        )
        return {'items': items, 'coverage': 'configured' if configured else 'unavailable', 'external_mutation': False}

    def verify_integration(self, context: Any, *, provider: str = 'amazon_sp_api') -> dict[str, Any]:
        """Perform one bounded read-only smoke test against a configured provider."""
        supported = {'amazon_sp_api', 'amazon_sp_api_catalog', 'amazon_sp_api_pricing', 'amazon_sp_api_reports', 'amazon_ads_api'}
        if provider not in supported:
            raise DomainError('integration_provider_not_supported', 'Provider de verificação não suportado.')
        account_id = str(getattr(context, 'account_id', '') or context['account_id'])
        marketplace_id = str(getattr(context, 'marketplace_id', '') or context['marketplace_id'])
        try:
            marketplace_defaults(marketplace_id)
            if provider == 'amazon_ads_api':
                result = AmazonAdsApiClient(SecretVaultProvider()).fetch_campaigns(marketplace_id=marketplace_id)
                observed = result.get('status') == 'observed'
                return {'status': 'verified' if observed else 'failed', 'provider': provider,
                        'error_code': None if observed else result.get('status'),
                        'http_status': result.get('provider_status'),
                        'items_seen': len(result.get('campaigns', [])) if isinstance(result.get('campaigns'), list) else 0,
                        'external_mutation': False}
            settings = AmazonSettings.from_env(self._amazon_runtime_env())
            if settings.seller_id != account_id or settings.marketplace_id != marketplace_id:
                return {'status': 'blocked', 'provider': provider, 'error_code': 'context_credentials_mismatch',
                        'items_seen': 0, 'external_mutation': False}
            if provider != 'amazon_sp_api':
                if provider == 'amazon_sp_api_reports':
                    report_type = str(os.getenv('AMAZON_SP_API_REPORT_TYPE', '')).strip() or None
                    result = SpApiReportsClient(SecretVaultProvider()).fetch_latest_report_rows(
                        marketplace_id=marketplace_id,
                        report_type=report_type,
                    )
                    if result.get('status') == 'completed':
                        status = 'verified'
                    elif result.get('status') == 'waiting_data':
                        status = 'waiting_data'
                    else:
                        status = 'failed'
                    response = {'status': status, 'provider': provider,
                            'error_code': result.get('status') if status == 'failed' else None,
                            'http_status': result.get('provider_status'),
                            'items_seen': len(result.get('items', [])) if isinstance(result.get('items'), list) else 0,
                            'external_mutation': False}
                    if status == 'failed' and result.get('provider_status') == 400 and not report_type:
                        response['resolution_hint'] = {
                            'code': 'report_type_required',
                            'required_env': 'AMAZON_SP_API_REPORT_TYPE',
                            'next_action': 'Configure a permitted SP-API report type before retrying Reports verification.',
                        }
                    return response
                products = self.list_products(context)
                asin = next((str(item.get('asin')).strip().upper() for item in products
                             if isinstance(item, Mapping) and item.get('asin')), '')
                if not asin:
                    return {'status': 'blocked', 'provider': provider, 'error_code': 'asin_required',
                            'items_seen': 0, 'external_mutation': False}
                client = SpApiCatalogPricingClient(SecretVaultProvider())
                result = (client.fetch_catalog_item(asin=asin, marketplace_id=marketplace_id)
                          if provider == 'amazon_sp_api_catalog'
                          else client.fetch_competitive_pricing(asin=asin, marketplace_id=marketplace_id))
                observed = result.get('status') == 'observed'
                response = {'status': 'verified' if observed else 'failed', 'provider': provider,
                        'error_code': None if observed else result.get('status'),
                        'http_status': result.get('provider_status'), 'items_seen': 1 if observed else 0,
                        'external_mutation': False}
                if result.get('resolution_hint'):
                    response['resolution_hint'] = result['resolution_hint']
                return response
            client = AmazonReadClient(settings)
            try:
                page = client.search_listings()
            finally:
                client.close()
            items = page.get('items') if isinstance(page, Mapping) else []
            return {'status': 'verified', 'provider': provider, 'items_seen': len(items) if isinstance(items, list) else 0,
                    'sample_skus': [str(item.get('sku')) for item in items[:5] if isinstance(item, Mapping)],
                    'observed_at': datetime.now(timezone.utc).isoformat(), 'external_mutation': False}
        except UnknownMarketplace:
            return {'status': 'blocked', 'provider': provider, 'error_code': 'marketplace_unknown',
                    'items_seen': 0, 'external_mutation': False}
        except AmazonReadError as exc:
            return {'status': 'failed', 'provider': provider, 'error_code': exc.code,
                    'http_status': exc.status, 'items_seen': 0, 'external_mutation': False}

    # --- Pontos 3, 4, 5, 7: Executable Autonomy, Orphan Domain Modules & Conceptual Schema ---
    def execute_with_autonomy(self, context: Any, *, proposal_id: str, revision_id: str, payload: Mapping[str, Any],
                              rule_ref: str, action_class: str, amount: str, actor_id: str,
                              idempotency_key: str) -> dict[str, Any]:
        if not str(revision_id).isdigit() or int(revision_id) < 1:
            raise DomainError('invalid_revision', 'Revisão de proposta inválida.')
        pause = self._db().get_pause(context)
        if pause.get('status') != 'running':
            raise DomainError('pause_barrier_active', 'Barreira de pausa ativa bloqueia execução autônoma.')
        rules = self.list_autonomy_rules(context)
        rule_row = next((r for r in rules if r.get('rule_ref') == rule_ref and r.get('status') == 'active'), None)
        if not rule_row:
            raise DomainError('autonomy_rule_not_found', 'Regra de autonomia ativa não encontrada.')
        sim = self.simulate_autonomy_rule(context, rule_ref=rule_ref, action_class=action_class, amount=amount)
        if sim.get('status') != 'allowed':
            raise DomainError('autonomy_policy_denied', f"Ação fora da janela da regra autônoma: {sim.get('status')}.")
        p_hash = proposal_hash(payload)
        proposals = self.list_proposals(context)
        prop = next((p for p in proposals if str(p.get('id')) == str(proposal_id)), None)
        if not prop:
            raise DomainError('proposal_not_found', 'Proposta não encontrada.')
        proposal_payload = prop.get('payload')
        if not isinstance(proposal_payload, Mapping):
            raise DomainError('proposal_payload_invalid', 'Payload da proposta não é válido para autonomia.')
        if proposal_hash(proposal_payload) != p_hash:
            raise ConflictError('O payload autônomo diverge do conteúdo da proposta atual.')
        if prop.get('status') == 'draft':
            self._db().record_approval(
                context, proposal_id, revision=int(revision_id), payload=proposal_payload,
                actor_id=f"autonomy:{rule_ref}", decision='approved',
                reason=f"Aprovação autônoma autorizada pela regra {rule_ref}",
                idempotency_key=f"auto-approve:{idempotency_key}",
            )
        else:
            # Non-draft proposals must still carry an active, persisted
            # approval for the exact revision and payload hash. An autonomy
            # rule cannot silently revive a revoked or changed approval.
            ApprovalService(self._db()).applicable_for_dispatch(
                context, proposal_id, revision=int(revision_id), payload=payload,
            )
        prepared = self.prepare_execution(
            context, proposal_id=proposal_id, revision_id=revision_id, payload=payload,
            idempotency_key=f"auto-prep:{idempotency_key}", mode='autonomous',
            autonomy_rule_id=str(rule_row['id']),
        )
        sent = self.send_execution(
            context, str(prepared['id']), expected_version=int(prepared['version']),
            idempotency_key=f"auto-send:{idempotency_key}",
        )
        return {'execution': sent, 'rule_ref': rule_ref, 'autonomy_rule_id': rule_row['id'], 'actor_id': actor_id}

    def inspect_product_catalog(self, context: Any, product_id: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        product = self.get_product(context, product_id)
        data = dict(payload or {})
        ctx_dict = {'operation_id': context.operation_id, 'account_id': context.account_id, 'marketplace_id': context.marketplace_id}
        links = data.get('links') or ([{'asin': product.get('asin'), 'sku': product.get('sku'), 'offer_id': product.get('sku')}] if (product.get('asin') or product.get('sku')) else [])
        try:
            catalog_res = _inspect_catalog({
                'context': ctx_dict, 'product_id': product_id, 'links': links,
                'expected': data.get('expected') or {}, 'observed': product.get('observed') or {},
            })
            fields_in = data.get('fields') or [
                {'name': k, 'value': v, 'validation': 'valid' if v else 'pending'}
                for k, v in (product.get('attributes') or {}).items()
            ]
            listing_res = _validate_listing_package({
                'product_id': product_id, 'marketplace_id': context.marketplace_id,
                'base_version': str(product.get('version') or '1'), 'fields': fields_in,
                'assets': data.get('assets') or [],
            })
            variation_res = None
            if data.get('variation_family'):
                variation_res = _validate_variation_family({
                    'context': ctx_dict, 'product_id': product_id, **dict(data['variation_family']),
                })
        except (CatalogQualityError, ListingQualityError, VariationError) as exc:
            raise DomainError(exc.code, f'Falha na inspeção de catálogo/listing: {exc.code}') from exc
        ev = self._record(context, 'operator:catalog-inspection', {'catalog': catalog_res, 'listing': listing_res, 'variation': variation_res})
        external = None
        if bool(data.get('refresh_external')) and product.get('asin'):
            external = SpApiCatalogPricingClient().fetch_catalog_item(
                asin=str(product['asin']), marketplace_id=str(context.marketplace_id),
            )
        return {'catalog': catalog_res, 'listing': listing_res, 'variation': variation_res,
                'external_catalog': external, 'evidence_id': ev['id'], 'external_mutation': False}

    def preview_listing_diff(self, context: Any, *, product_id: str, proposed_payload: Mapping[str, Any],
                             expected_base_version: str, proposal_id: str | None = None) -> dict[str, Any]:
        product = self.get_product(context, product_id)
        observed = product.get('observed') or {}
        try:
            diff_prop = _prepare_listing_proposal(
                {'product_id': product_id, 'marketplace_id': context.marketplace_id,
                 'base_version': str(product.get('version') or '1'), 'draft': dict(proposed_payload),
                 'observed': observed},
                proposal_id=proposal_id or f"preview-{product_id}",
                expected_base_version=expected_base_version,
            )
            verification = _verify_listing_result(
                diff_prop, observed, observed_base_version=str(product.get('version') or '1'),
            )
        except ListingDiffError as exc:
            raise DomainError(exc.code, f'Conflito ou payload inválido no diff de listing: {exc.code}') from exc
        return {'proposal': diff_prop, 'verification': verification, 'external_mutation': False}

    def retrieve_context_rules(self, context: Any, *, category: str | None = None, program: str | None = None) -> dict[str, Any]:
        raw_rules = self.list_rules(context) if hasattr(self, 'list_rules') else []
        ctx_map = {'operation_id': context.operation_id, 'account_id': context.account_id,
                   'marketplace_id': context.marketplace_id, 'category': category, 'program': program}
        try:
            retrieved = _retrieve_rules(raw_rules, context=ctx_map)
        except RuleError:
            retrieved = {'rules': raw_rules, 'conflicts': [], 'missing_data': []}
        return {**retrieved, 'count': len(raw_rules), 'external_mutation': False}

    def review_diagnostic_hypothesis(self, context: Any, case_id: str, *, action: str, objective: str = '',
                                     hypothesis_id: str | None = None, statement: str | None = None,
                                     classification: str | None = None, explanation: str | None = None,
                                     field: str | None = None, selected_fact_id: str | None = None,
                                     rationale: str | None = None, evidence_refs: list[str] | None = None) -> dict[str, Any]:
        case = self.get_case(context, case_id)
        if not case:
            raise DomainError('case_not_found', 'Caso não encontrado.')
        review_id = f"rev-{case_id}"
        refs = list(evidence_refs or [])
        corr = f"corr-{case_id}"
        try:
            review = _prepare_review(
                review_id=review_id,
                case={'case_id': case_id, 'context': {
                    'operation_id': context.operation_id,
                    'account_id': context.account_id,
                    'marketplace_id': context.marketplace_id,
                }},
                objective=objective or case.get('report', ''),
                facts=[{'fact_id': selected_fact_id or 'f1', 'name': field or 'general', 'value': explanation or 'observed', 'evidence_refs': refs}] if refs else [],
                hypotheses=[{'hypothesis_id': hypothesis_id or 'h1', 'text': statement or case.get('hypothesis', ''), 'classification': 'hypothesis'}],
                correlation_id=corr,
            )
            if action == 'resolve_hypothesis' and hypothesis_id and classification and explanation:
                res = _resolve_hypothesis(
                    review, hypothesis_id=hypothesis_id, classification=classification,
                    explanation=explanation, evidence_refs=refs, expected_version=1, correlation_id=corr,
                )
            elif action == 'resolve_contradiction' and field and selected_fact_id and rationale:
                res = _resolve_contradiction(
                    review, field=field, selected_fact_id=selected_fact_id, rationale=rationale,
                    evidence_refs=refs, expected_version=1, correlation_id=corr,
                )
            else:
                res = review
        except DiagnosticReviewError as exc:
            raise DomainError(exc.code, f'Revisão diagnóstica inválida: {exc.code}') from exc
        if hasattr(self._db(), 'upsert_hypothesis'):
            self._db().upsert_hypothesis(
                context, case_id=case_id, statement=statement or case.get('hypothesis', ''),
                classification=classification if classification in {'observed', 'inferred', 'hypothesis', 'confirmed', 'disputed', 'unavailable'} else 'hypothesis',
                explanation=explanation or rationale, evidence_refs=refs,
            )
        return {'review': res, 'external_mutation': False}

    def transition_case_lifecycle(self, context: Any, case_id: str, *, target_status: str, expected_version: int,
                                  actor_id: str, reason: str | None = None, resolution_summary: str | None = None,
                                  evidence_refs: list[str] | None = None, outcome_status: str = 'verified',
                                  limitations: list[str] | None = None, learning: list[Mapping[str, Any]] | None = None,
                                  follow_up: Mapping[str, Any] | None = None) -> dict[str, Any]:
        case = self.get_case(context, case_id)
        if not case:
            raise DomainError('case_not_found', 'Caso não encontrado.')
        if int(case['version']) != expected_version:
            raise ConflictError('Versão do caso desatualizada.')
        case_obj = {
            'case_id': case_id, 'status': case['status'], 'version': expected_version,
            'context': {
                'operation_id': context.operation_id,
                'account_id': context.account_id,
                'marketplace_id': context.marketplace_id,
            },
        }
        refs = list(evidence_refs or [])
        corr = f"case-tr-{case_id}-v{expected_version}"
        try:
            if target_status == 'completed':
                transitioned = _close_case(
                    case_obj, expected_version=expected_version, actor_id=actor_id, correlation_id=corr,
                    resolution_summary=resolution_summary or 'Caso concluído com verificação.', evidence_refs=refs,
                )
                consolidated = _consolidate_case_result(
                    case=transitioned, outcome_status=outcome_status,
                    outcome_summary=resolution_summary or 'Caso consolidado.',
                    evidence_refs=refs, limitations=list(limitations or []), follow_up=follow_up,
                    learning=list(learning or []), expected_version=transitioned['version'], correlation_id=corr,
                )
            elif case['status'] in {'completed', 'cancelled'} and target_status == 'investigating':
                transitioned = _reopen_case(
                    case_obj, expected_version=expected_version, actor_id=actor_id, correlation_id=corr,
                    reason=reason or 'Reabertura para nova evidência.', evidence_refs=refs,
                )
                consolidated = None
            else:
                transitioned = _transition_case(
                    case_obj, target_status=target_status, expected_version=expected_version,
                    actor_id=actor_id, correlation_id=corr, reason=reason,
                    evidence_refs=refs, resolution_summary=resolution_summary,
                )
                consolidated = None
        except (CaseLifecycleError, CaseLearningError) as exc:
            raise DomainError(exc.code, f'Transição de caso inválida: {exc.code}') from exc
        updated = self._db().update_case(
            context, case_id, expected_version=expected_version,
            status=transitioned['status'], verified=(target_status == 'completed'),
        )
        if hasattr(self._db(), 'record_verification'):
            self._db().record_verification(
                context, case_id=case_id, target_type='case', target_id=case_id,
                outcome=transitioned['status'], observed_before={'status': case['status']},
                observed_after={'status': transitioned['status'], 'consolidated': consolidated},
                evidence_refs=refs, verified_by=actor_id,
            )
        return {'case': updated, 'lifecycle': transitioned, 'consolidation': consolidated, 'external_mutation': False}

    def draft_and_authorize_experiment(self, context: Any, *, hypothesis: str, design: str, population: list[str],
                                       primary_metric: str, guardrails: list[Mapping[str, Any]], baseline_ref: str,
                                       decision_rules: list[Mapping[str, Any]], product_id: str | None = None) -> dict[str, Any]:
        exp_id = f"exp-{uuid4().hex[:8]}"
        try:
            draft = _draft_experiment(
                experiment_id=exp_id, hypothesis=hypothesis, design=design, population=population,
                intervention_proposal_ref=None, primary_metric=primary_metric,
                guardrails=guardrails, baseline_ref=baseline_ref, decision_rules=decision_rules,
                budget_policy_ref=None,
            )
        except ExperimentError as exc:
            raise DomainError(exc.code, f'Rascunho de experimento inválido: {exc.code}') from exc
        persisted = None
        if hasattr(self._db(), 'upsert_experiment'):
            persisted = self._db().upsert_experiment(
                context, product_id=product_id, hypothesis=hypothesis, design=design,
                primary_metric=primary_metric, status='draft', guardrails=guardrails, decision_rules=decision_rules,
            )
        return {'experiment': persisted or draft, 'draft': draft, 'external_mutation': False}

    def record_experiment_decision_record(self, context: Any, *, experiment_id: str, reviewer_id: str,
                                          decision: str, rationale: str, evaluation: Mapping[str, Any]) -> dict[str, Any]:
        # The HTTP contract uses marketplace language while the domain record
        # keeps a smaller, auditable vocabulary. Normalize at the boundary.
        canonical_decision = {
            'keep': 'maintain',
            'scale': 'maintain',
            'adjust': 'revise',
            'revert': 'stop',
        }.get(decision, decision)
        try:
            rec = _record_experiment_decision(
                experiment={'experiment_id': experiment_id, 'version': evaluation.get('version', 1), 'status': 'completed'},
                evaluation=evaluation, decision_id=f"dec-{uuid4().hex[:8]}",
                reviewer_id=reviewer_id, decision=canonical_decision, rationale=rationale,
            )
        except ExperimentDecisionError as exc:
            raise DomainError(exc.code, f'Decisão de experimento inválida: {exc.code}') from exc
        if hasattr(self._db(), 'upsert_experiment'):
            try:
                UUID(experiment_id)
                self._db().upsert_experiment(
                    context, experiment_id=experiment_id, hypothesis=str(evaluation.get('hypothesis') or 'Experimento'),
                    design='controlled', primary_metric=str(evaluation.get('primary_metric') or 'conversion'),
                    status='completed', evaluation=evaluation, decision=rec,
                )
            except Exception:
                pass
        return {'decision': rec, 'external_mutation': False}

    def propose_commercial_price_limit(self, context: Any, *, scenarios: Mapping[str, Any],
                                       minimum_contribution: str, approver_ref: str | None = None) -> dict[str, Any]:
        try:
            res = _propose_price_limit(scenarios, minimum_contribution=Decimal(minimum_contribution), approver_ref=approver_ref)
        except (PricingScenarioError, InvalidOperation) as exc:
            raise DomainError(getattr(exc, 'code', 'price_limit_invalid'), 'Proposta de limite de preço inválida.') from exc
        return {**res, 'external_mutation': False}

    def propose_logistics_operational_limits(self, context: Any, *, assessment: Mapping[str, Any], demand_units: int) -> dict[str, Any]:
        try:
            res = _propose_operational_limits(assessment, demand_units=demand_units)
        except OfferReadinessError as exc:
            raise DomainError(exc.code, 'Limites operacionais inválidos.') from exc
        return {**res, 'external_mutation': False}

    def compare_amazon_programs(self, context: Any, *, assessments: list[Mapping[str, Any]], need: str) -> dict[str, Any]:
        try:
            res = _compare_programs(assessments, account_id=context.account_id, marketplace_id=context.marketplace_id, need=need)
        except ProgramSupportError as exc:
            raise DomainError(exc.code, 'Comparação de programas inválida.') from exc
        return {**res, 'external_mutation': False}

    def review_support_case_dossier(self, context: Any, *, dossier: Mapping[str, Any], reviewer_id: str, approved: bool = False) -> dict[str, Any]:
        try:
            res = _review_support_dossier(
                dossier, context={'operation_id': context.operation_id, 'account_id': context.account_id, 'marketplace_id': context.marketplace_id},
                reviewer_id=reviewer_id, approved=approved,
            )
        except ProgramSupportError as exc:
            raise DomainError(exc.code, 'Revisão de dossiê de suporte inválida.') from exc
        return {**res, 'external_mutation': False}

    def verify_account_health_resolution(self, context: Any, *, before: Mapping[str, Any], after: Mapping[str, Any],
                                         evidence_refs: list[str], observed_at: str) -> dict[str, Any]:
        try:
            res = _verify_resolution(before, after, evidence_refs=evidence_refs, observed_at=observed_at)
        except AccountHealthError as exc:
            raise DomainError(exc.code, 'Verificação de resolução inválida.') from exc
        return {**res, 'external_mutation': False}

    def prepare_health_correction_plan(self, context: Any, *, findings: list[Mapping[str, Any]],
                                       case_ref: str, owner_id: str, authorized: bool = False) -> dict[str, Any]:
        try:
            res = _prepare_correction_plan(findings, case_ref=case_ref, owner_id=owner_id, authorized=authorized)
        except AccountHealthError as exc:
            raise DomainError(exc.code, 'Plano de correção inválido.') from exc
        return {**res, 'external_mutation': False}

    def derive_quality_metric(self, context: Any, *, metric_id: str, numerator_value: Decimal,
                              denominator_value: Decimal, period: str, source_ref: str) -> dict[str, Any]:
        try:
            scope = f"{context.operation_id}:{context.account_id}:{context.marketplace_id}"
            num = MetricObservation(metric_id=f"{metric_id}:num", value=numerator_value, period=period,
                                    scope=scope, currency=context.currency, evidence_ids=(source_ref,), status='available')
            den = MetricObservation(metric_id=f"{metric_id}:den", value=denominator_value, period=period,
                                    scope=scope, currency=context.currency, evidence_ids=(source_ref,), status='available')
            derived = _derive_metric(metric_id, num, den)
        except MetricQualityError as exc:
            raise DomainError(exc.code, 'Cálculo de métrica derivada inválido.') from exc
        return {'metric_id': derived.metric_id, 'value': str(derived.value) if derived.value is not None else None,
                'status': derived.status, 'formula': derived.formula, 'period': period,
                'reason': derived.warnings[0] if derived.warnings else None,
                'warnings': list(derived.warnings), 'evidence_ids': list(derived.evidence_ids),
                'external_mutation': False}

    def upsert_operation_context(self, context: Any, *, account_name: str, marketplace_name: str, language: str = 'en_US') -> dict[str, Any]:
        if hasattr(self._db(), 'upsert_operation_context'):
            return self._db().upsert_operation_context(
                context, account_name=account_name, marketplace_name=marketplace_name,
                currency=getattr(context, 'currency', 'USD'), timezone_name=getattr(context, 'timezone', 'UTC'), language=language,
            )
        return {'operation_id': context.operation_id, 'account_id': context.account_id, 'marketplace_id': context.marketplace_id,
                'account_name': account_name, 'marketplace_name': marketplace_name}

    def list_operation_contexts(self, context: Any, *, limit: int = 100) -> list[dict[str, Any]]:
        if hasattr(self._db(), 'list_operation_contexts'):
            return self._db().list_operation_contexts(context, limit=limit)
        return []

    def list_catalog_and_offers(self, context: Any) -> dict[str, list[dict[str, Any]]]:
        if hasattr(self._db(), 'list_catalog_and_offers'):
            return self._db().list_catalog_and_offers(context)
        return {'catalog_items': [], 'seller_offers': []}

    def list_listing_versions(self, context: Any, *, product_id: str | None = None, sku: str | None = None) -> list[dict[str, Any]]:
        if hasattr(self._db(), 'list_listing_versions'):
            return self._db().list_listing_versions(context, product_id=product_id, sku=sku)
        return []

    def add_asset(self, context: Any, *, product_id: str | None, asset_type: str, stage: str,
                  url_or_ref: str, evidence_id: str | None = None, metadata: Mapping[str, Any] | None = None) -> dict[str, Any]:
        if hasattr(self._db(), 'add_asset'):
            return self._db().add_asset(context, product_id=product_id, asset_type=asset_type, stage=stage,
                                        url_or_ref=url_or_ref, evidence_id=evidence_id, metadata=metadata)
        return {'id': str(uuid4()), 'product_id': product_id, 'asset_type': asset_type, 'stage': stage, 'url_or_ref': url_or_ref}

    def list_assets(self, context: Any, *, product_id: str | None = None) -> list[dict[str, Any]]:
        if hasattr(self._db(), 'list_assets'):
            return self._db().list_assets(context, product_id=product_id)
        return []

    def list_metric_series(self, context: Any, *, metric_name: str | None = None, start_date: str | None = None, end_date: str | None = None) -> list[dict[str, Any]]:
        if hasattr(self._db(), 'list_metric_series'):
            return self._db().list_metric_series(context, metric_name=metric_name, start_date=start_date, end_date=end_date)
        return []

    def list_orchestrator_sessions(self, context: Any) -> list[dict[str, Any]]:
        if hasattr(self._db(), 'list_orchestrator_sessions'):
            return self._db().list_orchestrator_sessions(context)
        return []

    def list_external_snapshots(self, context: Any, *, provider: str | None = None,
                                limit: int = 50) -> list[dict[str, Any]]:
        if hasattr(self._db(), 'list_external_snapshots'):
            return self._db().list_external_snapshots(context, provider=provider, limit=limit)
        return []

    def run_checkpoint_sync(self, context: Any, *, provider: str = 'amazon_sp_api_reports',
                            rows: list[Mapping[str, Any]] | None = None) -> dict[str, Any]:
        client = SpApiReportsClient(SecretVaultProvider())
        sync = CheckpointSync(self._db())
        collected: list[dict[str, Any]] = []
        result = sync.run(
            context, provider,
            fetch_page=lambda cursor: client.fetch_page(account_id=context.account_id, marketplace_id=context.marketplace_id, cursor=cursor, rows_override=rows),
            persist_page=lambda batch: collected.extend(dict(item) for item in batch),
        )
        evidence_id = None
        snapshot = None
        if collected and hasattr(self._db(), 'create_evidence'):
            encoded = json.dumps(collected, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
            checksum = hashlib.sha256(encoded).hexdigest()
            observed_at = datetime.now(timezone.utc)
            evidence = self._db().create_evidence(
                context, source_type=provider, source_ref=f"{provider}:{checksum[:24]}",
                checksum=checksum, classification='operational', observed_at=observed_at,
                collected_at=observed_at, metadata={'row_count': len(collected), 'status': result.status},
                idempotency_key=f"snapshot-evidence:{provider}:{checksum}",
            )
            evidence_id = evidence.get('id')
            if hasattr(self._db(), 'persist_external_snapshot'):
                snapshot = self._db().persist_external_snapshot(
                    context, provider=provider, snapshot_ref=checksum[:32], checksum=checksum,
                    payload={'rows': collected}, row_count=len(collected), status='observed',
                    observed_at=observed_at, evidence_id=evidence_id,
                )
        return {'status': result.status, 'items_seen': result.items_seen, 'pages': result.pages,
                'warnings': list(result.warnings), 'evidence_id': evidence_id,
                'snapshot_id': snapshot.get('id') if snapshot else None,
                'external_mutation': False}

    def sync_catalog_pricing(self, context: Any, *, asin: str,
                             include_catalog: bool = True,
                             include_pricing: bool = True) -> dict[str, Any]:
        """Fetch bounded Catalog/Pricing observations and persist one snapshot."""
        clean_asin = str(asin).strip().upper()
        if not clean_asin or not (10 <= len(clean_asin) <= 20):
            raise DomainError('asin_invalid', 'ASIN inválido para sincronização Catalog/Pricing.')
        if not include_catalog and not include_pricing:
            raise DomainError('sync_sources_required', 'Selecione Catalog, Pricing ou ambos.')
        client = SpApiCatalogPricingClient(SecretVaultProvider())
        observations: dict[str, Any] = {'asin': clean_asin, 'marketplace_id': str(context.marketplace_id)}
        if include_catalog:
            observations['catalog'] = client.fetch_catalog_item(
                asin=clean_asin, marketplace_id=str(context.marketplace_id))
        if include_pricing:
            observations['pricing'] = client.fetch_competitive_pricing(
                asin=clean_asin, marketplace_id=str(context.marketplace_id))
        statuses = [str(item.get('status')) for item in observations.values()
                    if isinstance(item, Mapping) and item.get('status')]
        status = 'observed' if any(item == 'observed' for item in statuses) else 'blocked'
        encoded = json.dumps(observations, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
        checksum = hashlib.sha256(encoded).hexdigest()
        observed_at = datetime.now(timezone.utc)
        evidence_id = None
        snapshot_id = None
        if hasattr(self._db(), 'create_evidence'):
            evidence = self._db().create_evidence(
                context, source_type='amazon:catalog-pricing',
                source_ref=f'amazon:catalog-pricing:{clean_asin}:{checksum[:16]}',
                checksum=checksum, classification='operational', observed_at=observed_at,
                collected_at=observed_at, metadata={'asin': clean_asin, 'observations': observations,
                                                     'status': status},
                idempotency_key=f'catalog-pricing:{clean_asin}:{checksum}',
            )
            evidence_id = evidence.get('id')
            if hasattr(self._db(), 'persist_external_snapshot'):
                snapshot = self._db().persist_external_snapshot(
                    context, provider='amazon_sp_api_catalog_pricing', snapshot_ref=checksum[:32],
                    checksum=checksum, payload=observations, row_count=1, status=status,
                    observed_at=observed_at, evidence_id=evidence_id)
                snapshot_id = snapshot.get('id') if snapshot else None
        return {'status': status, 'asin': clean_asin, 'observations': observations,
                'evidence_id': evidence_id, 'snapshot_id': snapshot_id,
                'external_mutation': False, 'observed_at': observed_at.isoformat()}

    def run_ads_sync(self, context: Any) -> dict[str, Any]:
        """Fetch and persist a bounded, read-only Amazon Ads campaign snapshot."""
        client = AmazonAdsApiClient(SecretVaultProvider())
        result = client.fetch_campaigns(marketplace_id=str(context.marketplace_id))
        if result.get('status') != 'observed':
            return {**result, 'provider': client.provider, 'external_mutation': False}
        campaigns = result.get('campaigns')
        if not isinstance(campaigns, list):
            return {'status': 'ads_invalid_payload', 'provider': client.provider,
                    'external_mutation': False, 'campaigns': []}
        bounded = [dict(item) for item in campaigns[:500] if isinstance(item, Mapping)]
        encoded = json.dumps(bounded, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
        checksum = hashlib.sha256(encoded).hexdigest()
        observed_at = datetime.now(timezone.utc)
        evidence_id = None
        snapshot_id = None
        if hasattr(self._db(), 'create_evidence'):
            evidence = self._db().create_evidence(
                context, source_type='amazon:ads-campaigns',
                source_ref=f'amazon_ads_api_campaigns:{checksum[:24]}', checksum=checksum,
                classification='operational', observed_at=observed_at, collected_at=observed_at,
                metadata={'row_count': len(bounded), 'campaigns': bounded},
                idempotency_key=f'ads-snapshot-evidence:{checksum}',
            )
            evidence_id = evidence.get('id')
            if hasattr(self._db(), 'persist_external_snapshot'):
                snapshot = self._db().persist_external_snapshot(
                    context, provider='amazon_ads_api_campaigns', snapshot_ref=checksum[:32],
                    checksum=checksum, payload={'campaigns': bounded}, row_count=len(bounded),
                    status='observed', observed_at=observed_at, evidence_id=evidence_id,
                )
                snapshot_id = snapshot.get('id') if snapshot else None
        return {'status': 'completed', 'provider': client.provider, 'items_seen': len(bounded),
                'campaigns': bounded, 'evidence_id': evidence_id, 'snapshot_id': snapshot_id,
                'observed_at': observed_at.isoformat(), 'external_mutation': False}

    def dispatch_notification_channel(self, context: Any, *, channel: str, recipient: str, subject: str, body: str,
                                      quiet_hours_active: bool = False, execute_external: bool = False,
                                      authorization_ref: str | None = None) -> dict[str, Any]:
        if quiet_hours_active:
            return NotificationDispatcher(SecretVaultProvider()).dispatch(
                channel=channel, recipient=recipient, subject=subject, body=body, quiet_hours_active=True,
            )
        if channel in {"email", "webhook"} and not execute_external:
            return {"status": "eligible_for_review", "reason": "external_authorization_required",
                    "channel": channel, "external_mutation": False}
        if channel in {"email", "webhook"} and not authorization_ref:
            return {"status": "blocked", "reason": "authorization_reference_required",
                    "channel": channel, "external_mutation": False}
        return NotificationDispatcher(SecretVaultProvider()).dispatch(
            channel=channel, recipient=recipient, subject=subject, body=body, quiet_hours_active=quiet_hours_active,
        )

    def render_export_download(self, context: Any, export_id: str, *, fmt: str = 'json', actor_id: str) -> tuple[bytes, str, str]:
        export = self.get_export(context, export_id)
        if not export:
            raise DomainError('export_not_found', 'Exportação não encontrada no contexto.')
        try:
            job = _request_export(
                export_id=str(export['id']), report_id=str((export.get('payload') or {}).get('report', {}).get('report_id') or export['kind']),
                scope={'operation_id': context.operation_id, 'account_id': context.account_id, 'marketplace_id': context.marketplace_id},
                actor_id=actor_id, requested_at=str(export.get('created_at') or datetime.now(timezone.utc).isoformat()),
            )
            ready = _complete_export(job, artifact_ref=f"export:{export['id']}", generated_at=datetime.now(timezone.utc).isoformat())
            _download_export(ready, context={'operation_id': context.operation_id, 'account_id': context.account_id, 'marketplace_id': context.marketplace_id},
                             access_allowed=True, now=datetime.now(timezone.utc).isoformat())
        except ReportExportError:
            pass
        return render_export_artifact(export, fmt=fmt)


def _agents() -> dict[str, Any]:
    return {"health": AccountHealthAgent(), "account": AccountHealthAgent(), "catalog": CatalogAgent(), "market": MarketAgent(), "content": ContentAgent(), "custom": CustomAgent(), "logistics": LogisticsAgent(), "finance": FinanceAgent(), "ads": AdsAgent(), "intelligence": IntelligenceAgent(), "experiments": ExperimentsAgent(), "rules": RulesAgent(), "programs": ProgramsAgent()}


def _diagnostic(scope: ContextScope, specialty: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    agent = _agents().get(specialty.lower())
    if not agent: raise DomainError("specialty_not_found", "Especialidade não registrada.")
    body = dict(payload); body.setdefault("scope", scope.to_dict()); result = agent.analyze(body)
    return {"run_id": str(uuid4()), "specialty": specialty.lower(), "scope": scope.to_dict(), "result": result.to_dict(), "mode": agent.mode}


def _conversation(scope: ContextScope, *, command_id: str, message: str, memory: list[Mapping[str, Any]] | None = None) -> dict[str, Any]:
    triage = OrchestratorBridge().receive({"command_id": command_id, "context": scope.to_dict(), "objective": message, "memory": memory or []})
    missing = triage["missing_data"]
    return {"conversation_id": command_id, "status": triage["status"], "intent": triage["intent"], "missing_data": missing, "answer": ("Dados necessários antes de iniciar: " + ", ".join(missing)) if missing else "Demanda registrada para análise assistida; nenhuma alteração externa foi executada.", "sources": []}


worker_platform = WorkerPlatform()

__all__ = ["WorkerPlatform", "worker_platform"]
