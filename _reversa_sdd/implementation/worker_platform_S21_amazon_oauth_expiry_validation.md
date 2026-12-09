# Worker Platform — S21 Amazon OAuth expiry validation

## Escopo

Validação fail-closed da resposta OAuth do conector Amazon read-only. Os
testes usam `httpx.MockTransport`; nenhuma credencial ou chamada real foi
utilizada.

## Implementado

- `expires_in` precisa existir, ser inteiro positivo e não booleano.
- Respostas com valor ausente, fracionário, string, zero ou negativo retornam
  `amazon_invalid_token_response`.
- Token inválido ou expiração inválida não são armazenados no cache local.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest -q tests/test_amazon_read.py tests/test_amazon_schema.py tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_status_api.py` — 58 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Autorização e disponibilidade reais do OAuth/SP-API continuam externas; o
conector permanece sem operações de escrita.
