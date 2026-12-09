# Worker Platform — S21 — normalização de nomes required Amazon

## Escopo

Evitar nomes de campos `required` com espaços periféricos no documento de
schema Amazon.

## Implementado

- nome deve ser igual à própria forma `strip()`;
- espaços periféricos agora geram `amazon_schema_invalid_document`;
- validações anteriores de vazio, duplicidade, tipo e limite permanecem;
- teste mockado cobre nome com espaço inicial.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 19 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- A semântica de campos condicionais continua dependente do schema e fora do
  escopo deste parser mínimo.
