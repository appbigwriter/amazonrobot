# Worker Platform — S21 category requirements failure audit

## Escopo

Auditoria de falhas Amazon na consulta de requisitos de categoria. O fluxo é
read-only e foi validado apenas com backend/mock HTTP.

## Implementado

- `AmazonReadError` na rota de requisitos gera evento
  `amazon:category-requirements` com `result=failed`.
- Metadata contém somente `error_code`; schema, status HTTP e mensagem bruta
  não são persistidos nem retornados.
- O handler HTTP mantém resposta 502 sanitizada.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_category_requirements_api.py`

## Verificação

- `python -m pytest -q tests/test_category_requirements_api.py tests/test_amazon_import_api.py tests/test_integration_status_api.py tests/test_amazon_import_resumption.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 64 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Consulta efetiva de Product Type Definitions continua condicionada à
capacidade SP-API autorizada; nenhuma chamada real foi realizada.
