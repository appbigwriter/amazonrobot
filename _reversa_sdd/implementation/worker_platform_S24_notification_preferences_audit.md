# Worker Platform — S24 notification preferences audit

## Entrega

A leitura de preferências agora registra `notification:preferences-read` com o ator autenticado, contexto e somente a versão da preferência. A mudança completa a trilha de leitura/escrita do centro de notificações sem registrar canais/destinos ou qualquer segredo desnecessário.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_notification_delivery_api.py`

## Verificação

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notifications.py tests/test_notification_contracts.py
12 passed, 194 warnings in 1.09s
python -m compileall -q src/team_amazon tests
git diff --check
```

Os avisos são depreciações do FastAPI/Python. Nenhuma operação externa foi executada.
