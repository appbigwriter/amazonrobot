# Worker Platform — S21 — isolamento do header OAuth Amazon

## Escopo

Impedir que um token Listings Items herdado do cliente HTTP seja enviado ao
host OAuth `api.amazon.com`.

## Implementado

- `_strip_sensitive_headers` remove `x-amz-access-token` por padrão;
- chamadas Listings Items optam explicitamente por manter o token recém-obtido;
- request OAuth remove token stale, além de Authorization/Cookie/proxy headers;
- MockTransport verifica ausência no host OAuth e presença no host Amazon API.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py tests/test_amazon_schema.py -q` — 64 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- Credenciais reais não são usadas no teste; a proteção é exercida por
  transporte HTTP mockado.
