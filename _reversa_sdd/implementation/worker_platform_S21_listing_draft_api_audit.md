# Worker Platform — S21 — auditoria do rascunho de listing Amazon

## Escopo

Adicionar observabilidade contextual ao endpoint de preparação de rascunho,
sem persistir conteúdo editorial no evento de auditoria.

## Implementado

- `POST /api/products/{product_id}/listing-draft` audita sucesso como
  `prepared`;
- falhas `AmazonReadError` e `DomainError` são auditadas como `failed`;
- códigos são sanitizados e o evento registra apenas `idempotency_key`, status
  ou código de erro;
- conteúdo do rascunho não aparece na auditoria;
- testes mockados cobrem sucesso e falha de identidade.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_listing_draft_api.py`

## Verificação

- `python -m pytest tests/test_listing_draft_api.py tests/test_category_requirements_service.py tests/test_category_requirements_api.py -q` — 11 passed.
- `python -m compileall -q src/team_amazon tests/test_listing_draft_api.py tests/test_category_requirements_service.py tests/test_category_requirements_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- Geração OpenAI e persistência real de proposta permanecem dependentes de
  capacidades autorizadas; o contrato desta fatia não publica listing.
