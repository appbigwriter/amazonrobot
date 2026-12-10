from datetime import datetime, timezone
import base64
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from team_amazon.api import create_app
from team_amazon.api_service import WorkerPlatform
from team_amazon.persistence import PostgresPersistence


@pytest.mark.integration
def test_human_verification_and_task_completion_are_contextual_and_audited(monkeypatch):
    dsn = dotenv_values(Path(__file__).parents[1] / '.env').get('DATABASE_URL')
    if not dsn:
        pytest.skip('DATABASE_URL not configured')
    scope = {'operation_id': 'task-http-test-' + str(uuid4()), 'account_id': 'test-seller', 'marketplace_id': 'test-market'}
    for key, value in {'DATABASE_URL': dsn, 'CONTROL_TOWER_PROJECT_ID': scope['operation_id'],
                       'AMAZON_SP_API_SELLER_ID': scope['account_id'], 'AMAZON_MARKETPLACE_ID': scope['marketplace_id'],
                       'AUTHORITY_OPERATOR_TOKEN': 'task-operator', 'AUTHORITY_REVIEWER_TOKEN': 'task-reviewer',
                       'AUTHORITY_OPERATOR_OPERATIONS': scope['operation_id'],
                       'AUTHORITY_OPERATOR_ACCOUNTS': scope['account_id'],
                       'AUTHORITY_OPERATOR_MARKETPLACES': scope['marketplace_id'],
                       'AUTHORITY_REVIEWER_OPERATIONS': scope['operation_id'],
                       'AUTHORITY_REVIEWER_ACCOUNTS': scope['account_id'],
                       'AUTHORITY_REVIEWER_MARKETPLACES': scope['marketplace_id']}.items():
        monkeypatch.setenv(key, value)
    operator = {'Authorization': 'Bearer task-operator'}
    reviewer = {'Authorization': 'Bearer task-reviewer'}
    db = PostgresPersistence(dsn)
    try:
        case = db.create_case(scope, report='Test evidence', hypothesis='Requires manual review')
        task = db.create_task(scope, case_id=case['id'], title='Review fixture report', assignee='operator', criterion='Reviewed evidence')
        now = datetime.now(timezone.utc)
        basis = db.create_evidence(scope, source_type='diagnostic', source_ref='Identified fixture', checksum=str(uuid4()),
            classification='test', observed_at=now, collected_at=now, metadata={'case_id': case['id']})
        with TestClient(create_app(WorkerPlatform(db))) as client:
            path = '/api/tasks/' + task['id'] + '/transition'
            body = {'context': scope, 'status': 'in_progress', 'expected_version': 99}
            assert client.post(path, json=body, headers=operator).status_code == 409
            started = client.post(path, json={**body, 'expected_version': 1}, headers=operator)
            assert started.status_code == 200
            completion = {'context': scope, 'status': 'completed', 'expected_version': 2, 'evidence_ids': [basis['id']]}
            assert client.post(path, json=completion, headers=operator).status_code == 400
            verification = {'context': scope, 'result': 'passed', 'note': 'Reviewed the identified fixture report.', 'evidence_refs': [basis['id']]}
            verification_path = '/api/cases/' + case['id'] + '/verification'
            assert client.post(verification_path, json=verification, headers=operator).status_code == 403
            reviewed = client.post(verification_path, json=verification, headers=reviewer)
            assert reviewed.status_code == 200
            verification_id = reviewed.json()['evidence_id']
            completed = client.post(path, json={**completion, 'evidence_ids': [verification_id]}, headers=operator)
            assert completed.status_code == 200
            assert completed.json()['status'] == 'completed'
            audit = next(e for e in db.list_audit(scope) if e['action'] == 'task:completed')
            assert audit['metadata']['evidence_ids'] == [verification_id]
    finally:
        with db._scoped(scope) as cursor:
            for table in ('audit_events', 'idempotency_keys', 'approval_decisions', 'proposals', 'evidences', 'tasks', 'cases', 'products'):
                cursor.execute(f'DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s', (scope['operation_id'],))
        db.close()


@pytest.mark.integration
def test_case_http_close_and_reopen_requires_persisted_evidence(monkeypatch):
    """Exercise the public case lifecycle contract, including the reopen gate."""
    dsn = dotenv_values(Path(__file__).parents[1] / '.env').get('DATABASE_URL')
    if not dsn:
        pytest.skip('DATABASE_URL not configured')
    scope = {'operation_id': 'case-reopen-http-' + str(uuid4()), 'account_id': 'test-seller', 'marketplace_id': 'test-market'}
    for key, value in {'DATABASE_URL': dsn, 'CONTROL_TOWER_PROJECT_ID': scope['operation_id'],
                       'AMAZON_SP_API_SELLER_ID': scope['account_id'], 'AMAZON_MARKETPLACE_ID': scope['marketplace_id'],
                       'AUTHORITY_OPERATOR_TOKEN': 'case-operator',
                       'AUTHORITY_OPERATOR_OPERATIONS': scope['operation_id'],
                       'AUTHORITY_OPERATOR_ACCOUNTS': scope['account_id'],
                       'AUTHORITY_OPERATOR_MARKETPLACES': scope['marketplace_id']}.items():
        monkeypatch.setenv(key, value)
    headers = {'Authorization': 'Bearer case-operator'}
    db = PostgresPersistence(dsn)
    try:
        with TestClient(create_app(WorkerPlatform(db))) as client:
            created = client.post('/api/cases', json={
                'context': scope, 'report': 'HTTP lifecycle fixture',
                'hypothesis': 'Reabertura exige nova evidência',
            }, headers=headers)
            assert created.status_code == 201
            case_id = created.json()['id']

            uploaded = client.post('/api/evidences/upload', json={
                'context': scope, 'filename': 'reopen-proof.txt', 'content_type': 'text/plain',
                'content_base64': base64.b64encode(b'persisted reopen proof').decode('ascii'),
                'classification': 'case-resolution', 'case_id': case_id,
            }, headers=headers)
            assert uploaded.status_code == 201
            evidence_id = uploaded.json()['id']

            version = 1
            for target in ('investigating', 'prepared', 'executing', 'verification'):
                response = client.post(f'/api/cases/{case_id}/transition', json={
                    'context': scope, 'target_status': target, 'expected_version': version,
                }, headers=headers)
                assert response.status_code == 200, response.text
                version += 1

            closed = client.post(f'/api/cases/{case_id}/transition', json={
                'context': scope, 'target_status': 'completed', 'expected_version': version,
                'resolution_summary': 'Correção confirmada por evidência persistida.',
                'evidence_refs': [evidence_id],
                'outcome_status': 'confirmed',
                'follow_up': {'owner_id': 'operator-1', 'next_action': 'Revalidar indicadores', 'next_review': '2026-12-17'},
            }, headers=headers)
            assert closed.status_code == 200, closed.text
            assert closed.json()['case']['status'] == 'completed'
            version += 1

            rejected = client.post(f'/api/cases/{case_id}/transition', json={
                'context': scope, 'target_status': 'investigating', 'expected_version': version,
                'reason': 'Recorrência detectada', 'evidence_refs': [],
            }, headers=headers)
            assert rejected.status_code == 400
            assert rejected.json()['error']['code'] == 'reopen_evidence_required'

            reopened = client.post(f'/api/cases/{case_id}/transition', json={
                'context': scope, 'target_status': 'investigating', 'expected_version': version,
                'reason': 'Recorrência detectada após nova leitura', 'evidence_refs': [evidence_id],
            }, headers=headers)
            assert reopened.status_code == 200, reopened.text
            assert reopened.json()['case']['status'] == 'investigating'
            assert reopened.json()['lifecycle']['events'][-1]['kind'] == 'CaseReopened'
    finally:
        with db._scoped(scope) as cursor:
            for table in ('audit_events', 'idempotency_keys', 'approval_decisions', 'proposals', 'evidences', 'tasks', 'cases', 'products'):
                cursor.execute(f'DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s', (scope['operation_id'],))
        db.close()


@pytest.mark.integration
def test_task_http_creation_is_idempotent(monkeypatch):
    dsn = dotenv_values(Path(__file__).parents[1] / '.env').get('DATABASE_URL')
    if not dsn:
        pytest.skip('DATABASE_URL not configured')
    scope = {'operation_id': 'task-idempotency-' + str(uuid4()), 'account_id': 'test-seller', 'marketplace_id': 'test-market'}
    for key, value in {'DATABASE_URL': dsn, 'CONTROL_TOWER_PROJECT_ID': scope['operation_id'],
                       'AMAZON_SP_API_SELLER_ID': scope['account_id'], 'AMAZON_MARKETPLACE_ID': scope['marketplace_id'],
                       'AUTHORITY_OPERATOR_TOKEN': 'task-idempotency-operator',
                       'AUTHORITY_OPERATOR_OPERATIONS': scope['operation_id'],
                       'AUTHORITY_OPERATOR_ACCOUNTS': scope['account_id'],
                       'AUTHORITY_OPERATOR_MARKETPLACES': scope['marketplace_id']}.items():
        monkeypatch.setenv(key, value)
    headers = {'Authorization': 'Bearer task-idempotency-operator'}
    db = PostgresPersistence(dsn)
    try:
        with TestClient(create_app(WorkerPlatform(db))) as client:
            case = client.post('/api/cases', json={
                'context': scope, 'report': 'Idempotent task', 'hypothesis': 'Retry must not duplicate',
            }, headers=headers)
            assert case.status_code == 201, case.text
            payload = {'context': scope, 'case_id': case.json()['id'], 'title': 'Review once',
                       'assignee': 'operator', 'criterion': 'Evidence reviewed', 'idempotency_key': 'task-once'}
            first = client.post('/api/tasks', json=payload, headers=headers)
            repeated = client.post('/api/tasks', json={**payload, 'title': 'Changed retry'}, headers=headers)
            assert first.status_code == 201 and repeated.status_code == 201
            assert repeated.json()['id'] == first.json()['id']
            assert repeated.json()['title'] == 'Review once'
    finally:
        with db._scoped(scope) as cursor:
            for table in ('audit_events', 'idempotency_keys', 'tasks', 'cases'):
                cursor.execute(f'DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s', (scope['operation_id'],))
        db.close()


@pytest.mark.integration
def test_task_http_lists_persisted_dependency_graph(monkeypatch):
    dsn = dotenv_values(Path(__file__).parents[1] / '.env').get('DATABASE_URL')
    if not dsn:
        pytest.skip('DATABASE_URL not configured')
    scope = {'operation_id': 'task-dag-http-' + str(uuid4()), 'account_id': 'test-seller', 'marketplace_id': 'test-market'}
    for key, value in {'DATABASE_URL': dsn, 'CONTROL_TOWER_PROJECT_ID': scope['operation_id'],
                       'AMAZON_SP_API_SELLER_ID': scope['account_id'], 'AMAZON_MARKETPLACE_ID': scope['marketplace_id'],
                       'AUTHORITY_OPERATOR_TOKEN': 'task-dag-operator',
                       'AUTHORITY_OPERATOR_OPERATIONS': scope['operation_id'],
                       'AUTHORITY_OPERATOR_ACCOUNTS': scope['account_id'],
                       'AUTHORITY_OPERATOR_MARKETPLACES': scope['marketplace_id']}.items():
        monkeypatch.setenv(key, value)
    headers = {'Authorization': 'Bearer task-dag-operator'}
    db = PostgresPersistence(dsn)
    try:
        with TestClient(create_app(WorkerPlatform(db))) as client:
            case = client.post('/api/cases', json={'context': scope, 'report': 'DAG', 'hypothesis': 'Dependency order'}, headers=headers)
            assert case.status_code == 201, case.text
            base = {'context': scope, 'case_id': case.json()['id'], 'assignee': 'operator', 'criterion': 'Review'}
            first = client.post('/api/tasks', json={**base, 'title': 'Collect evidence'}, headers=headers)
            assert first.status_code == 201, first.text
            second = client.post('/api/tasks', json={**base, 'title': 'Review evidence', 'depends_on': [first.json()['id']]}, headers=headers)
            assert second.status_code == 201, second.text
            listed = client.get('/api/tasks', params={**scope, 'case_id': case.json()['id']}, headers=headers)
            assert listed.status_code == 200, listed.text
            dependency = next(item for item in listed.json()['items'] if item['id'] == second.json()['id'])
            assert dependency['depends_on'] == [first.json()['id']]
    finally:
        with db._scoped(scope) as cursor:
            for table in ('audit_events', 'idempotency_keys', 'tasks', 'cases'):
                cursor.execute(f'DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s', (scope['operation_id'],))
        db.close()


@pytest.mark.integration
def test_case_priority_and_recurrence_are_persisted_and_idempotent(monkeypatch):
    dsn = dotenv_values(Path(__file__).parents[1] / '.env').get('DATABASE_URL')
    if not dsn:
        pytest.skip('DATABASE_URL not configured')
    scope = {'operation_id': 'case-workflow-http-' + str(uuid4()), 'account_id': 'test-seller', 'marketplace_id': 'test-market'}
    for key, value in {'DATABASE_URL': dsn, 'CONTROL_TOWER_PROJECT_ID': scope['operation_id'],
                       'AMAZON_SP_API_SELLER_ID': scope['account_id'], 'AMAZON_MARKETPLACE_ID': scope['marketplace_id'],
                       'AUTHORITY_OPERATOR_TOKEN': 'case-workflow-operator',
                       'AUTHORITY_OPERATOR_OPERATIONS': scope['operation_id'],
                       'AUTHORITY_OPERATOR_ACCOUNTS': scope['account_id'],
                       'AUTHORITY_OPERATOR_MARKETPLACES': scope['marketplace_id']}.items():
        monkeypatch.setenv(key, value)
    headers = {'Authorization': 'Bearer case-workflow-operator'}
    db = PostgresPersistence(dsn)
    try:
        with TestClient(create_app(WorkerPlatform(db))) as client:
            case = client.post('/api/cases', json={'context': scope, 'report': 'Priorizar', 'hypothesis': 'Impacto'}, headers=headers)
            assert case.status_code == 201, case.text
            case_id = case.json()['id']
            task = client.post('/api/tasks', json={'context': scope, 'case_id': case_id, 'title': 'Tarefa crítica', 'assignee': 'ops', 'criterion': 'Revisar'}, headers=headers)
            assert task.status_code == 201, task.text
            prioritized = client.post(f'/api/cases/{case_id}/tasks/{task.json()["id"]}/prioritize', json={
                'context': scope, 'expected_version': 1, 'impact': 1, 'urgency': 0.8, 'confidence': 0.9,
                'cost': 0.1, 'effort': 0.2, 'criticality': 1,
            }, headers=headers)
            assert prioritized.status_code == 200, prioritized.text
            assert prioritized.json()['task']['priority'] == 920
            recurrence = client.post(f'/api/cases/{case_id}/recurrences', json={
                'context': scope, 'recurrence_key': 'low-traffic-2026-12', 'reason': 'Problema voltou',
                'evidence_refs': ['evidence-external'], 'expected_version': 2,
            }, headers=headers)
            assert recurrence.status_code == 200, recurrence.text
            assert recurrence.json()['recurrence']['status'] == 'open'
            duplicate = client.post(f'/api/cases/{case_id}/recurrences', json={
                'context': scope, 'recurrence_key': 'low-traffic-2026-12', 'reason': 'Retry',
                'evidence_refs': ['evidence-external'], 'expected_version': 3,
            }, headers=headers)
            assert duplicate.status_code == 200, duplicate.text
            assert duplicate.json()['deduplicated'] is True
    finally:
        with db._scoped(scope) as cursor:
            for table in ('audit_events', 'idempotency_keys', 'tasks', 'cases'):
                cursor.execute(f'DELETE FROM custom_amazonrobot.{table} WHERE operation_id=%s', (scope['operation_id'],))
        db.close()
