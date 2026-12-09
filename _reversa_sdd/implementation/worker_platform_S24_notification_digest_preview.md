# Worker Platform S24 — preview de frequência digest

## Escopo

Alinhar o preview de entrega à preferência persistida de frequência, distinguindo digest de entrega imediata pendente.

## Implementado

- Preferência `digest` retorna `queued_digest` com conteúdo interno preparado, sem dispatch externo.
- `off` e janela silenciosa continuam `suppressed` com `content=None`.
- Canais externos não configurados continuam bloqueados antes da política.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_policy.py` — 10 passed.
- Roundtrip PostgreSQL confirma preferência digest e preview `queued_digest`.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Digest permanece apenas preparado localmente; não há envio externo.
