# Worker Platform — S24 notification read audit

## Entrega

Corrigi a trilha de auditoria do centro de notificações: `POST /api/notifications/{notification_id}/read` agora registra `notification:read` após a atualização contextual/versionada, incluindo somente referência opaca e versão. Criação, preferências e reconciliação de delivery já tinham eventos próprios; o conjunto fica consistente para reconstruir a interação sem expor conteúdo de outra conta.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_notification_delivery_api.py`

## Verificação

```text
python -m pytest -q tests/test_notification_delivery_api.py tests/test_notifications.py tests/test_notification_contracts.py
12 passed, 194 warnings in 1.10s
python -m compileall -q src/team_amazon tests
git diff --check
```

Avisos são depreciações do FastAPI/Python no ambiente. Nenhuma operação externa foi executada.
