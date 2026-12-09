# Worker Platform — S24 notification grouping

## Entrega

`GET /api/notifications` ganhou `grouped=true` opcional. O modo agrupa eventos pelo `group_key`, conserva `event_ids`, maior severidade e item mais recente, e retorna paginação explícita como consolidada (`next_cursor=null`). O modo padrão permanece plano/retrocompatível. A auditoria inclui a escolha de agrupamento, sem conteúdo de notificações.

## Arquivos

- `src/team_amazon/api_service.py`
- `src/team_amazon/api.py`
- `tests/test_notification_delivery_api.py`

## Verificação

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notifications.py tests/test_notification_contracts.py
12 passed, 196 warnings in 1.01s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma entrega externa ou operação Amazon/Supabase foi executada.
