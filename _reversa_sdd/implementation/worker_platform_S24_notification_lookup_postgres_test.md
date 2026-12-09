# Worker Platform S24 — teste PostgreSQL do lookup de notificação

## Escopo

Cobrir diretamente `get_notification` após a troca do histórico/preview para lookup por ID.

## Verificação

- `python -m pytest -q tests/test_notification_persistence.py tests/test_notification_api.py tests/test_notification_delivery_api.py` — 3 passed.
- Roundtrip confirma retorno no contexto/destinatário corretos e ausência (`None`) em conta estrangeira.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma alteração de schema ou mutação externa foi necessária.
