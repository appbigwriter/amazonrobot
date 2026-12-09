# Worker Platform — S19 Custom proposal revision

## Entrega

Completei o ciclo de revisão da proposta Custom no mesmo runtime contextual:

- `POST /api/products/{product_id}/custom/proposals/{proposal_id}/revision` aplica alterações somente contra `expected_revision` exata.
- Revisões preservam histórico/hash do contrato puro, limpam aprovação anterior e retornam `ready_for_review` ou `pending`.
- Cada revisão é persistida como evidência `operator:custom-proposal-revision`, com idempotência e filtro pelos três identificadores de contexto.
- A aprovação subsequente usa a revisão mais recente; aprovação de revisão obsoleta é rejeitada antes de qualquer gravação.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_custom_api.py`

## Verificação

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_readiness.py tests/test_custom_flow.py tests/test_custom_proposals.py
27 passed, 188 warnings in 1.21s
python -m compileall -q src/team_amazon tests
git diff --check
```

Os avisos são apenas depreciações do FastAPI/Python no ambiente. Não houve gravação Supabase/Amazon nem alteração de schema nesta fatia.

## Pendência

A ativação externa continua não executada por desenho; o endpoint permanece um handoff verificável e fail-closed.
