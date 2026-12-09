# Worker Platform S24 — escopo do histórico de entrega de notificações

## Escopo

Revisão do endpoint `GET /api/notifications/{notification_id}/delivery-history` para impedir referências inexistentes ou não pertencentes ao destinatário autenticado.

## Implementado

- `WorkerPlatform.notification_delivery_history` agora recebe o destinatário autenticado e confirma a notificação via consulta contextual antes de ler auditoria.
- Notificação inexistente, de outro destinatário ou fora do contexto retorna `notification_not_found` (HTTP 404); nenhum evento é exposto.
- O histórico continua redigido, paginado e somente assistido, sem dispatch externo.

## Testes e verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py` — 2 passed.
- O teste de entrega inclui referência inexistente e valida HTTP 404/código `notification_not_found`.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Arquivos

- `src/team_amazon/api_service.py`
- `src/team_amazon/api.py`
- `tests/test_notification_delivery_api.py`

## Pendências

- Nenhuma migração ou escrita externa foi necessária.
- A listagem de auditoria permanece dependente do repositório PostgreSQL contextual já existente.
