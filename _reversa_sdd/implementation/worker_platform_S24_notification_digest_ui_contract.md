# Worker Platform S24 — compatibilidade do preview digest

## Escopo

Alinhar a semântica de digest ao contrato HTTP/UI existente sem classificar a prévia como erro.

## Implementado

- Política local continua distinguindo digest de entrega imediata.
- Resposta HTTP mantém `status=pending` (estado já suportado pela UI) e informa `reason=queued_digest` e `frequency=digest`.
- `off`/quiet continuam `suppressed` com conteúdo nulo; nenhum dispatch externo é realizado.

## Verificação

- `python -m pytest -q tests/test_notification_delivery_api.py tests/test_notification_api.py tests/test_notification_policy.py` — 10 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Uma futura UI pode exibir `queued_digest` explicitamente usando `reason`; o contrato atual permanece retrocompatível.
