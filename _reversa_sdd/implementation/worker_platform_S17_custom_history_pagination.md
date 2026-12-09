# Worker Platform S17 — histórico de proposta Custom paginado

## Escopo

Endurecimento de `GET /api/products/{product_id}/custom/proposals/{proposal_id}/history`, que antes devolvia a linha do tempo inteira sem limites explícitos.

## Implementado

- Serviço e rota aceitam `limit` bounded de 1–100 e `cursor` não negativo.
- Resposta inclui `total` e `next_cursor`, mantendo somente campos redigidos (sem modelo bruto, payload de produção ou dados sensíveis).
- Validação de produto/contexto e comportamento de não mutação permanecem inalterados.

## Verificação

- `python -m pytest -q tests/test_custom_api.py tests/test_custom_proposal_api.py` — 2 passed.
- Teste cobre primeira página, cursor seguinte e limite HTTP inválido.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- A coleta interna ainda usa a listagem contextual de evidências existente; a resposta HTTP está bounded.
- Nenhuma migração ou mutação Amazon/Supabase foi necessária.
