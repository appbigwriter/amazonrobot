# Worker Platform — S24 notification delivery-preview audit

## Entrega

`POST /api/notifications/{notification_id}/delivery-preview` agora registra `notification:delivery-preview` após a rechecagem do destinatário e preferências. A auditoria contém somente canal, configuração e estado (`pending` ou `suppressed`), nunca título, conteúdo, destino externo ou segredo. Preparações bloqueadas continuam sem qualquer dispatch.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_notification_delivery_api.py`

## Verificação

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notifications.py tests/test_notification_contracts.py
12 passed, 194 warnings in 1.11s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma operação Amazon/Supabase ou envio de provedor foi executado.
