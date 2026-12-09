# Worker Platform — S24 notification list audit

## Entrega

Consultas `GET /api/notifications` agora registram `notification:list` com filtros, cursor, limite e total. O evento não inclui títulos, destinatários, referências ou conteúdo da notificação; escopo e autorização continuam sendo aplicados antes da consulta.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_notification_delivery_api.py`

## Verificação

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notifications.py tests/test_notification_contracts.py
12 passed, 194 warnings in 1.07s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma operação Amazon/Supabase ou entrega externa foi executada.
