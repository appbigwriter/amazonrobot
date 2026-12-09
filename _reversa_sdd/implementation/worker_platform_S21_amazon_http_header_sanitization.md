# Worker Platform — S21 Amazon HTTP header sanitization

## Escopo

Hardening da fronteira HTTP do conector Amazon read-only. O objetivo é evitar
que headers/auth padrão de um cliente injetado sejam enviados a endpoints de
token ou Listings Items.

## Implementado

- Requests de token removem `Authorization`, `Proxy-Authorization`, `Cookie` e
  `x-amz-security-token`, usando `auth=None`.
- Requests `get_listing` e `search_listings` aplicam a mesma sanitização,
  preservando somente `x-amz-access-token` fornecido pelo servidor.
- Redirecionamentos continuam desabilitados.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest -q tests/test_amazon_read.py tests/test_amazon_schema.py tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_status_api.py` — 49 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Credenciais e endpoints reais continuam dependentes de capacidade autorizada;
nenhuma chamada externa foi executada.
