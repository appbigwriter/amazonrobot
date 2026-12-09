# Worker Platform — S21 — duplicidade de marketplaces no schema Amazon

## Escopo

Rejeitar Product Type Definitions que listem o mesmo marketplace mais de uma
vez.

## Implementado

- `marketplaceIds` agora exige IDs únicos, além de strings não vazias;
- definição duplicada falha como `amazon_schema_invalid_definition`;
- teste MockTransport cobre lista duplicada junto dos formatos já inválidos.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 24 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- A registry local continua definindo quais marketplaces são aceitos pelo
  produto.
