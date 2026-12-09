# Worker Platform — S24 notification delivery preview

## Entrega

Adicionei `POST /api/notifications/{notification_id}/delivery-preview` para preparar uma entrega interna/externa sem disparar provedor. O service recarrega a notificação exclusivamente para o destinatário autenticado e contexto atual, normaliza o formato persistido (`recipient_id` para o contrato puro `recipient_ids`) e consulta preferências efetivas. Canais externos sem configuração permanecem `suppressed` com conteúdo nulo; o resultado sempre declara `external_mutation=not_executed`.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_notification_delivery_api.py`

## Verificação

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notifications.py tests/test_notification_contracts.py
12 passed, 192 warnings in 0.97s
python -m compileall -q src/team_amazon tests
git diff --check
```

Os avisos são depreciações do FastAPI/Python no ambiente. Não houve envio de email/SMS/webhook, mutação Amazon ou gravação Supabase.

## Pendência

Um worker/provedor autorizado ainda precisa executar e reconciliar a entrega física; este endpoint é somente uma preparação auditável.
