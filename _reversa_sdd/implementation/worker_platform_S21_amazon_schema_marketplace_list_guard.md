# Worker Platform — S21 — lista de marketplaces do schema Amazon

## Escopo

Validar IDs de marketplace presentes na resposta Product Type Definition.

## Implementado

- cada item de `marketplaceIds` precisa ser string não vazia;
- IDs compostos apenas por espaços agora geram
  `amazon_schema_invalid_definition`;
- a verificação de pertencimento ao marketplace configurado permanece ativa;
- teste mockado cobre lista mista com ID válido e entrada em branco.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 20 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- A registry local continua responsável por suportar novos marketplaces de
  forma explícita.
