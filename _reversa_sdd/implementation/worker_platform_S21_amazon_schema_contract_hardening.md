# Worker Platform — S21 Amazon schema contract hardening

## Escopo

Hardening read-only do adaptador Product Type Definitions, ligado às stories
de catálogo/schema e integração Amazon. Todos os testes usam transporte mockado;
nenhuma chamada real ou publicação foi realizada.

## Implementado

- `locale` e `parentage_level` são validados como strings não vazias e
  limitadas a 100 caracteres antes do request.
- `marketplaceIds` da definição exige lista de strings; shape inválido não é
  confundido com marketplace estrangeiro.
- Marketplace válido continua exigindo correspondência exata com o contexto
  configurado.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest -q tests/test_amazon_schema.py tests/test_amazon_read.py` — 40 passed.
- Suite Amazon/schema/listing/onboarding — 91 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Definições reais permanecem condicionadas a credenciais/capacidade SP-API
autorizadas. O adaptador continua sem operações de escrita.
