# Worker Platform S24 — lookup direto de notificação

## Escopo

Evitar falso `notification_not_found` no histórico de entrega quando o destinatário possui mais de 100 notificações.

## Implementado

- `PostgresPersistence.get_notification` consulta uma notificação por ID com filtros explícitos de operação, conta, marketplace e destinatário.
- `WorkerPlatform.notification_delivery_history` usa o lookup direto quando disponível; doubles antigos continuam usando fallback bounded.
- O histórico mantém redaction, paginação de auditoria e retorno 404 para referências fora do contexto.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py` — 2 passed.
- Roundtrip PostgreSQL valida criação, entrega, histórico, reconciliação e leitura contextual.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração foi necessária; consulta usa a tabela contextual de notificações existente.
- Não há dispatch externo neste fluxo.
