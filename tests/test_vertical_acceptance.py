"""Cross-layer acceptance: browser contract, PostgreSQL and a restarted API instance."""
from pathlib import Path
from uuid import uuid4
from contextlib import ExitStack

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.persistence import PostgresPersistence


@pytest.mark.integration
def test_browser_contract_survives_server_restart_and_denies_foreign_context(monkeypatch):
    cfg = dotenv_values(Path(__file__).resolve().parents[1] / '.env')
    dsn = cfg.get('DATABASE_URL')
    if not dsn:
        pytest.skip('DATABASE_URL not configured')
    # Amazon import is fail-closed for marketplaces without a local contract.
    scope = {'operation_id': 'vertical-test-' + str(uuid4()), 'account_id': 'test-seller', 'marketplace_id': 'A2Q3Y263D00KWC'}
    monkeypatch.setenv('DATABASE_URL', dsn)
    monkeypatch.setenv('CONTROL_TOWER_PROJECT_ID', scope['operation_id'])
    monkeypatch.setenv('AMAZON_SP_API_SELLER_ID', scope['account_id'])
    monkeypatch.setenv('AMAZON_MARKETPLACE_ID', scope['marketplace_id'])
    monkeypatch.setenv('AUTHORITY_OPERATOR_TOKEN', 'vertical-operator-token')
    monkeypatch.setenv('AUTHORITY_VIEWER_TOKEN', 'vertical-viewer-token')
    monkeypatch.setenv('AUTHORITY_REVIEWER_TOKEN', 'vertical-reviewer-token')
    monkeypatch.setenv('AUTHORITY_OPERATOR_OPERATIONS', scope['operation_id'])
    monkeypatch.setenv('AUTHORITY_OPERATOR_ACCOUNTS', scope['account_id'])
    monkeypatch.setenv('AUTHORITY_OPERATOR_MARKETPLACES', scope['marketplace_id'])
    monkeypatch.setenv('AUTHORITY_REVIEWER_OPERATIONS', scope['operation_id'])
    monkeypatch.setenv('AUTHORITY_REVIEWER_ACCOUNTS', scope['account_id'])
    monkeypatch.setenv('AUTHORITY_REVIEWER_MARKETPLACES', scope['marketplace_id'])
    operator = {'Authorization': 'Bearer vertical-operator-token'}
    viewer = {'Authorization': 'Bearer vertical-viewer-token'}
    db = PostgresPersistence(dsn)
    second_db = PostgresPersistence(dsn)
    clients = ExitStack()
    try:
        first = clients.enter_context(TestClient(create_app(WorkerPlatform(db))))
        login = first.post('/api/session', json={'authority_token': 'vertical-operator-token'})
        assert login.status_code == 200
        assert login.json()['contexts'][0]['operation_id'] == scope['operation_id']
        created = first.post('/api/products', json={'context': scope, 'name': 'Vertical acceptance', 'sku': 'TEST-SKU'}, headers=operator)
        assert created.status_code == 201
        product = created.json().get('product', created.json())
        assert product['sku'] == 'TEST-SKU'
        restarted = clients.enter_context(TestClient(create_app(WorkerPlatform(second_db))))
        listed = restarted.get('/api/products', params=scope, headers=operator)
        assert listed.status_code == 200
        assert product['id'] in [p['id'] for p in listed.json()['items']]
        denied = restarted.get('/api/products', params={**scope, 'account_id': 'foreign-seller'}, headers=operator)
        assert denied.status_code == 403
        denied_write = restarted.post('/api/products', json={'context': scope, 'name': 'Forbidden'}, headers=viewer)
        assert denied_write.status_code == 403
        dashboard = restarted.get('/api/dashboard', params=scope, headers=operator)
        assert dashboard.status_code == 200
        assert dashboard.json()['products']
        assert restarted.get('/api/unknown').status_code == 404
        import team_amazon.api_service as service
        snapshot = {'sku': 'IMPORTED-SKU', 'summaries': [{'marketplaceId': scope['marketplace_id'],
                    'itemName': 'Imported product', 'status': ['DISCOVERABLE']}],
                    'issues': [{'code': '18448', 'severity': 'WARNING', 'message': 'Missing dimensions; does not block display.'}]}
        class AmazonProvider:
            def __init__(self, settings): pass
            def search_listings(self, page_token=None): return {'items': [snapshot]}
            def get_listing(self, sku): return {**snapshot, 'attributes': {'material': 'provided'}}
            def close(self): pass
        monkeypatch.setattr(service, 'AmazonReadClient', AmazonProvider)
        for key in ('AMAZON_SP_API_CLIENT_ID', 'AMAZON_SP_API_CLIENT_SECRET', 'AMAZON_SP_API_REFRESH_TOKEN'):
            monkeypatch.setenv(key, 'test-value')
        monkeypatch.setenv('AMAZON_SP_API_ENDPOINT', 'https://sellingpartnerapi-na.amazon.com')
        monkeypatch.setenv('AMAZON_LISTING_LANGUAGE', 'en_US')
        imported = restarted.post('/api/amazon/import', json={'context': scope}, headers=operator)
        assert imported.status_code == 200
        imported_product = imported.json()['products'][0]
        assert restarted.post('/api/amazon/import', json={'context': scope}, headers=operator).status_code == 200
        assert len(restarted.get('/api/products', params=scope, headers=operator).json()['items']) == 2
        diagnostic_body = {'context': scope, 'specialty': 'orchestrator', 'command_id': 'test-diagnostic',
                           'payload': {'product_id': imported_product['id'], 'objective': 'Check visibility'}}
        diagnostic = restarted.post('/api/diagnostics/run', json=diagnostic_body, headers=operator)
        assert diagnostic.status_code == 200
        assert diagnostic.json()['status'] == 'waiting_data'
        assert any('DISCOVERABLE' in fact for fact in diagnostic.json()['facts'])
        repeated = restarted.post('/api/diagnostics/run', json=diagnostic_body, headers=operator)
        assert repeated.json()['case_id'] == diagnostic.json()['case_id']
        assert len(restarted.get('/api/cases', params=scope, headers=operator).json()['items']) == 1
        calls = []
        def generate(*args, **kwargs):
            calls.append(True)
            return {'status': 'draft', 'authorization_required': True, 'draft': {'title': 'Draft', 'bullet_points': [],
                    'description': '', 'backend_search_terms': '', 'missing_data': [], 'review_warnings': ['Review category']}}
        monkeypatch.setattr(service, 'generate_listing', generate)
        path = '/api/products/' + imported_product['id'] + '/listing-draft'
        body = {'context': scope, 'idempotency_key': 'test-listing'}
        first_draft = restarted.post(path, json=body, headers=operator)
        assert first_draft.status_code == 200
        assert restarted.post(path, json=body, headers=operator).json() == first_draft.json()
        assert len(calls) == 1
        assert len(restarted.get('/api/proposals', params=scope, headers=operator).json()['items']) == 1
        proposal = restarted.get('/api/dashboard', params=scope, headers=operator).json()['proposals'][0]
        approval_path = '/api/proposals/' + proposal['id'] + '/approve'
        approval = {'context': scope, 'revision_id': str(proposal['revision']), 'payload_hash': proposal['payload_hash']}
        assert restarted.post(approval_path, json=approval, headers=operator).status_code == 403
        reviewer = {'Authorization': 'Bearer vertical-reviewer-token'}
        assert restarted.post(approval_path, json={**approval, 'payload_hash': '0' * 64}, headers=reviewer).status_code == 409
        assert restarted.post(approval_path, json=approval, headers=reviewer).status_code == 200
        assert restarted.get('/api/proposals', params=scope, headers=operator).json()['items'][0]['status'] == 'approved'
        approvals = restarted.get('/api/proposals/' + proposal['id'] + '/approvals', params=scope, headers=operator)
        assert approvals.status_code == 200
        assert approvals.json()['items'][0]['decision'] == 'approved'
        dispatch_check = restarted.post('/api/proposals/' + proposal['id'] + '/dispatch-check',
                                        json={'context': scope, 'revision_id': str(proposal['revision']),
                                              'payload': proposal['payload']}, headers=operator)
        assert dispatch_check.status_code == 200
        assert dispatch_check.json()['status'] == 'allowed'
        prepared_execution = restarted.post('/api/executions/prepare', json={
            'context': scope, 'proposal_id': proposal['id'], 'revision_id': str(proposal['revision']),
            'payload': proposal['payload'], 'idempotency_key': 'vertical-execution'}, headers=operator)
        assert prepared_execution.status_code == 201
        execution = prepared_execution.json()
        sent_execution = restarted.post('/api/executions/' + execution['id'] + '/send', json={
            'context': scope, 'expected_version': execution['version'], 'idempotency_key': 'vertical-send'}, headers=operator)
        assert sent_execution.status_code == 200 and sent_execution.json()['status'] == 'sent_assisted'
        in_flight = restarted.get('/api/executions/in-flight', params=scope, headers=operator)
        assert in_flight.status_code == 200 and in_flight.json()['action_in_flight'] is True
        assert [item['id'] for item in in_flight.json()['items']] == [execution['id']]
        reconciled_unknown = restarted.post('/api/executions/' + execution['id'] + '/reconcile', json={
            'context': scope, 'expected_version': sent_execution.json()['version'], 'outcome': 'unknown',
            'verification': {'source': 'vertical-fixture'}}, headers=operator)
        assert reconciled_unknown.status_code == 200 and reconciled_unknown.json()['status'] == 'unknown'
        reconciled = restarted.post('/api/executions/' + execution['id'] + '/reconcile', json={
            'context': scope, 'expected_version': reconciled_unknown.json()['version'], 'outcome': 'confirmed',
            'external_reference': 'vertical-fixture-ref', 'verification': {'applied': True}}, headers=operator)
        assert reconciled.status_code == 200 and reconciled.json()['status'] == 'confirmed'
        assert restarted.get('/api/executions/in-flight', params=scope, headers=operator).json()['items'] == []
        compensation = restarted.post('/api/executions/' + execution['id'] + '/compensation', json={
            'context': scope, 'desired_after': {'title': 'Compensação revisável'},
            'idempotency_key': 'vertical-compensation'}, headers=operator)
        assert compensation.status_code == 201
        assert compensation.json()['status'] == 'draft' and compensation.json()['authorization_required'] is True
        assert compensation.json()['before'] == proposal['payload']
        compensation_proposal = compensation.json()['proposal']
        compensation_approval = restarted.post(
            '/api/proposals/' + compensation_proposal['id'] + '/approve',
            json={'context': scope, 'revision_id': str(compensation_proposal['revision']),
                  'payload_hash': compensation_proposal['payload_hash']}, headers=reviewer)
        assert compensation_approval.status_code == 200
        compensation_dispatch = restarted.post(
            '/api/proposals/' + compensation_proposal['id'] + '/dispatch-check',
            json={'context': scope, 'revision_id': str(compensation_proposal['revision']),
                  'payload': compensation_proposal['payload']}, headers=operator)
        assert compensation_dispatch.status_code == 200 and compensation_dispatch.json()['status'] == 'allowed'
        compensation_execution_response = restarted.post('/api/executions/prepare', json={
            'context': scope, 'proposal_id': compensation_proposal['id'],
            'revision_id': str(compensation_proposal['revision']),
            'payload': compensation_proposal['payload'], 'idempotency_key': 'vertical-compensation-execution'},
            headers=operator)
        assert compensation_execution_response.status_code == 201
        compensation_execution = compensation_execution_response.json()
        compensation_sent = restarted.post('/api/executions/' + compensation_execution['id'] + '/send', json={
            'context': scope, 'expected_version': compensation_execution['version'],
            'idempotency_key': 'vertical-compensation-send'}, headers=operator)
        assert compensation_sent.status_code == 200 and compensation_sent.json()['status'] == 'sent_assisted'
        compensation_reconciled = restarted.post('/api/executions/' + compensation_execution['id'] + '/reconcile', json={
            'context': scope, 'expected_version': compensation_sent.json()['version'], 'outcome': 'confirmed',
            'external_reference': 'vertical-compensation-ref', 'verification': {'applied': True}}, headers=operator)
        assert compensation_reconciled.status_code == 200 and compensation_reconciled.json()['status'] == 'confirmed'
        listed_executions = restarted.get('/api/executions', params=scope, headers=operator)
        assert listed_executions.status_code == 200 and listed_executions.json()['items'][0]['status'] == 'confirmed'
        execution_export = restarted.post('/api/exports/executions', json={'context': scope, 'ttl_seconds': 300,
                                                                             'idempotency_key': 'vertical-export'}, headers=operator)
        assert execution_export.status_code == 201
        export_again = restarted.post('/api/exports/executions', json={'context': scope, 'ttl_seconds': 300,
                                                                        'idempotency_key': 'vertical-export'}, headers=operator)
        assert export_again.status_code == 201 and export_again.json()['id'] == execution_export.json()['id']
        exported = restarted.get('/api/exports/' + execution_export.json()['id'], params=scope, headers=operator)
        assert exported.status_code == 200 and exported.json()['payload']['schema'] == 'team_amazon.execution_export.v1'
        assert exported.headers['cache-control'] == 'no-store, max-age=0'
        assert 'attachment;' in exported.headers['content-disposition']
        export_metadata = restarted.get('/api/exports/' + execution_export.json()['id'] + '/metadata', params=scope, headers=operator)
        assert export_metadata.status_code == 200 and export_metadata.json()['item_count'] >= 1
        foreign_export = restarted.get('/api/exports/' + execution_export.json()['id'], params={**scope, 'account_id': 'foreign-seller'}, headers=operator)
        assert foreign_export.status_code == 403
        pending_execution = restarted.post('/api/executions/prepare', json={
            'context': scope, 'proposal_id': proposal['id'], 'revision_id': str(proposal['revision']),
            'payload': proposal['payload'], 'idempotency_key': 'vertical-execution-pending'}, headers=operator)
        assert pending_execution.status_code == 201
        pending = pending_execution.json()
        pause_requested = restarted.post('/api/pause/request', json={'context': scope, 'reason': 'Review external action'}, headers=reviewer)
        assert pause_requested.status_code == 200 and pause_requested.json()['status'] == 'requested'
        repeated_pause = restarted.post('/api/pause/request', json={'context': scope, 'reason': 'Review external action'}, headers=reviewer)
        assert repeated_pause.status_code == 200 and repeated_pause.json()['version'] == pause_requested.json()['version']
        pause_confirmed = restarted.post('/api/pause/confirm', json={'context': scope, 'expected_version': pause_requested.json()['version']}, headers=reviewer)
        assert pause_confirmed.status_code == 200 and pause_confirmed.json()['status'] == 'paused'
        blocked_prepare = restarted.post('/api/executions/prepare', json={
            'context': scope, 'proposal_id': proposal['id'], 'revision_id': str(proposal['revision']),
            'payload': proposal['payload'], 'idempotency_key': 'vertical-execution-after-pause'}, headers=operator)
        assert blocked_prepare.status_code == 409
        blocked_dispatch_while_paused = restarted.post('/api/proposals/' + proposal['id'] + '/dispatch-check',
                                                        json={'context': scope, 'revision_id': str(proposal['revision']),
                                                              'payload': proposal['payload']}, headers=operator)
        assert blocked_dispatch_while_paused.status_code == 409
        blocked_send = restarted.post('/api/executions/' + pending['id'] + '/send', json={
            'context': scope, 'expected_version': pending['version'], 'idempotency_key': 'vertical-send-after-pause'}, headers=operator)
        assert blocked_send.status_code == 409
        pause_resumed = restarted.post('/api/pause/resume', json={'context': scope, 'expected_version': pause_confirmed.json()['version']}, headers=reviewer)
        assert pause_resumed.status_code == 200 and pause_resumed.json()['status'] == 'running'
        stale_send = restarted.post('/api/executions/' + pending['id'] + '/send', json={
            'context': scope, 'expected_version': pending['version'], 'idempotency_key': 'vertical-send-after-resume'}, headers=operator)
        assert stale_send.status_code == 409
        revoked = restarted.post('/api/proposals/' + proposal['id'] + '/revoke',
                                 json={'context': scope, 'revision_id': str(proposal['revision']),
                                       'reason': 'Revisão de política antes do envio'}, headers=reviewer)
        assert revoked.status_code == 200
        blocked_dispatch = restarted.post('/api/proposals/' + proposal['id'] + '/dispatch-check',
                                          json={'context': scope, 'revision_id': str(proposal['revision']),
                                                'payload': proposal['payload']}, headers=operator)
        assert blocked_dispatch.status_code == 409
        approvals_after_revoke = restarted.get('/api/proposals/' + proposal['id'] + '/approvals', params=scope, headers=operator)
        assert [item['decision'] for item in approvals_after_revoke.json()['items']] == ['approved', 'revoked']
        audit_page = restarted.get('/api/audit', params={**scope, 'limit': 1, 'result': 'recorded', 'object_type': 'proposal'}, headers=operator)
        assert audit_page.status_code == 200
        assert len(audit_page.json()['items']) == 1 and audit_page.json()['next_cursor']
        audit_next = restarted.get('/api/audit', params={**scope, 'limit': 1, 'result': 'recorded', 'object_type': 'proposal', 'cursor': audit_page.json()['next_cursor']}, headers=operator)
        assert audit_next.status_code == 200 and len(audit_next.json()['items']) == 1
        audit_wrong_filter = restarted.get('/api/audit', params={**scope, 'limit': 1, 'result': 'allowed', 'object_type': 'proposal', 'cursor': audit_page.json()['next_cursor']}, headers=operator)
        assert audit_wrong_filter.status_code == 400
        audit_detail = restarted.get('/api/audit/' + audit_page.json()['items'][0]['id'], params=scope, headers=operator)
        assert audit_detail.status_code == 200 and audit_detail.json()['references'] == []
        hidden_reference = db.append_audit(scope, actor_id='test-user', actor_type='human', action='protected', object_type='case', object_id='case-unknown', result='recorded', metadata={'basis_refs': ['missing-evidence']})
        denied_detail = restarted.get('/api/audit/' + hidden_reference['id'], params=scope, headers=operator)
        assert denied_detail.status_code == 403
        report_body = {'context': scope, 'name': 'Acceptance report',
                       'csv_text': 'sku,date,sessions,page_views,orders\nTEST-SKU,2026-12-01,0,0,0\nIMPORTED-SKU,2026-12-01,,5,0\n'}
        report = restarted.post('/api/reports/import', json=report_body, headers=operator)
        assert report.status_code == 200
        assert restarted.post('/api/reports/import', json=report_body, headers=operator).json()['evidence_id'] == report.json()['evidence_id']
        report_history = restarted.get('/api/reports/history', params=scope, headers=operator)
        assert report_history.status_code == 200 and report_history.json()['items'][0]['rows_count'] == 2
        fresh = restarted.get('/api/dashboard', params=scope, headers=operator).json()
        sessions = next(metric for metric in fresh['metrics'] if metric['id'] == 'sessions')
        assert sessions['value'] == 0
        assert sessions['state'] == 'partial'
        invalid_report = {**report_body, 'csv_text': 'sku,date,sessions\nTEST-SKU,2026-12-01,NaN\n'}
        assert restarted.post('/api/reports/import', json=invalid_report, headers=operator).status_code == 400
        advice_calls = []
        def advise(facts, message, **kwargs):
            advice_calls.append(True)
            assert facts['product']
            return {'answer': 'Há dados de catálogo; precisamos entender o tráfego.', 'questions': ['Qual período devemos analisar?'],
                    'facts': ['Há produtos importados.'], 'hypotheses': [], 'missing_data': ['Período de análise'],
                    'evidence_refs': facts['evidence_refs'][:1], 'provider': 'test', 'usage': {}}
        monkeypatch.setattr(service, 'advise_operation', advise)
        conversation_body = {'context': scope, 'command_id': 'conversation-test', 'message': 'Por que não tenho visitas?'}
        conversation = restarted.post('/api/conversation', json=conversation_body, headers=operator)
        assert conversation.status_code == 200
        assert conversation.json()['questions']
        assert conversation.json()['references']
        assert restarted.post('/api/conversation', json=conversation_body, headers=operator).json() == conversation.json()
        assert len(advice_calls) == 1
    finally:
        clients.close()
        db.close()
        second_db.close()
        with PostgresPersistence(dsn) as cleanup:
            with cleanup._scoped(scope) as cursor:
                for table in ('audit_events', 'idempotency_keys', 'export_jobs', 'executions', 'pause_barriers', 'approval_decisions', 'proposals', 'evidences', 'tasks', 'cases', 'products'):
                    cursor.execute(f'DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s', (scope['operation_id'],))
