# Worker Platform — S24 notification delivery reconciliation

## Entrega

Completei o contrato local de entrega com `POST /api/notifications/{notification_id}/delivery-reconcile`. O método persistente revalida operação, conta, marketplace, destinatário e `expected_version` antes de atualizar `delivery_status`, incrementa tentativas/versionamento e mantém timeout como estado `unknown` com `retry=reconcile_first`. Estados aceitos são `accepted`, `delivered`, `failed`, `suppressed`, `expired`, `unknown` e `timeout`.

Não há envio de provedor neste endpoint: o resultado é somente reconciliação de um status já observado, com auditoria contextual e `external_mutation` preservado pelo fluxo assistido.

## Arquivos

- `src/team_amazon/persistence.py`
- `src/team_amazon/api_service.py`
- `src/team_amazon/api.py`
- `tests/test_notification_delivery_api.py`

## Verificação

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notifications.py tests/test_notification_contracts.py
12 passed, 194 warnings in 1.09s
python -m compileall -q src/team_amazon tests
git diff --check
```

Os avisos são apenas depreciações do FastAPI/Python. Nenhum provedor externo, Amazon ou Supabase foi acessado.
