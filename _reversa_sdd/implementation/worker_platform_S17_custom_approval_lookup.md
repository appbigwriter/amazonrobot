# Worker Platform S17 — lookup interno de replay de aprovação

## Escopo

Endurecimento do replay idempotente de aprovação Custom sem ampliar o payload público de evidências.

## Implementado

- `PostgresPersistence.get_evidence_by_idempotency` faz lookup único, explicitamente filtrado por operação, conta, marketplace, tipo de evidência e chave.
- `list_evidences` voltou a omitir `idempotency_key`, evitando expor chaves de comando em dashboard/históricos.
- `WorkerPlatform` usa o lookup dedicado quando disponível e mantém fallback compatível com doubles de teste.

## Verificação

- `python -m pytest -q tests/test_custom_api.py tests/test_custom_proposal_api.py tests/test_persistence.py` — 5 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração foi necessária; a coluna já existe na tabela contextual de evidências.
- Chaves continuam sem capacidade de publicar/alterar Amazon; o fluxo é apenas assistido.
