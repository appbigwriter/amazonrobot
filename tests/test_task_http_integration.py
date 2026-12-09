from datetime import datetime, timezone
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
