# Worker Platform — S19 Custom readiness/activation

## Escopo entregue

Implementei a fatia local e fail-closed de Amazon Custom sobre o runtime existente (`src/team_amazon`). O fluxo não faz enrollment, ativação, pedido, publicação nem qualquer mutação externa; a saída explícita é `external_mutation: not_executed`.

- `POST /api/products/{product_id}/custom/readiness`: valida necessidade, disponibilidade regional, adequação, elegibilidade, evidências/regras e registra o resultado contextualizado.
- `POST /api/products/{product_id}/custom/proposals`: compõe modelo, seleção, handoff de produção e versão em proposta revisável; persiste o dossiê como evidência idempotente.
- `POST /api/products/{product_id}/custom/proposals/{proposal_id}/approve`: exige ação `approve`, revisão otimista e referência de autorização; aprovação não é ativação.
- `POST /api/products/{product_id}/custom/proposals/{proposal_id}/activation-check`: revalida escopo, aprovação, autorização, modelo e regra atuais; versão obsoleta retorna `stale` e nenhuma ativação é requisitada.

As evidências e aprovações são filtradas pelo contexto completo (`operation_id`, `account_id`, `marketplace_id`). A checagem de `product_id` ocorre antes de qualquer mutação de evidência na aprovação. O runtime continua sendo `src/team_amazon`; os modelos de contexto compartilhados permanecem em `app/contracts` e são consumidos pela API/service.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_custom_api.py`

## Verificação

Comandos executados na raiz:

```text
python -m pytest -q tests/test_custom_api.py tests/test_custom_readiness.py tests/test_custom_flow.py tests/test_custom_proposals.py
27 passed, 186 warnings in 0.92s
python -m compileall -q src/team_amazon tests
git diff --check
```

Os avisos são depreciações do FastAPI/Python no ambiente de testes; não houve falha funcional. O bloqueio de integração externa/Supabase permanece preservado: esta fatia usa apenas o repositório injetado e não aplica migração nem chama Amazon.

## Pendências

- A ativação física de Amazon Custom continua deliberadamente fora do escopo até existir adapter/capacidade autorizada e verificação pós-ação.
- A persistência dedicada de propostas Custom pode ser adicionada posteriormente; neste slice o dossiê versionado é preservado como evidência contextual existente, evitando nova migração enquanto o contrato externo permanece assistido.
