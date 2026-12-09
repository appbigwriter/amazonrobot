# Worker Platform — S21 — marketplace em summaries Amazon

## Escopo

Impedir que resumo de listing sem marketplace seja tratado como pertencente ao
marketplace consultado.

## Implementado

- resumo presente agora exige `marketplaceId` textual;
- valor diferente continua falhando como `amazon_marketplace_mismatch`;
- campo ausente/malformado falha como `amazon_invalid_summary_shape`;
- itens sem `summaries` continuam aceitos pela busca, pois podem ser
  enriquecidos em consulta posterior;
- teste MockTransport cobre resumo vazio.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py tests/test_amazon_schema.py tests/test_amazon_import_resumption.py -q` — 71 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py tests/test_amazon_schema.py tests/test_amazon_import_resumption.py` — OK.
- `git diff --check` — OK.

## Pendências

- A regra de completude de summaries no importador continua aplicada no
  service, antes da persistência.
