# Worker Platform — S21 — SKU Listings Items Amazon

## Escopo

Impedir que SKU composto apenas por espaços seja aceito pelo conector de
listings.

## Implementado

- `_validate_listing_item` exige SKU textual com conteúdo não branco;
- busca paginada falha com `amazon_invalid_listing_shape` antes de devolver o
  item;
- consulta individual mantém a guarda de identidade SKU;
- teste MockTransport cobre SKU em branco na busca.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest tests/test_amazon_read.py -q` — 43 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_read.py` — OK.
- `git diff --check` — OK.

## Pendências

- Regras semânticas de SKU específicas de cada marketplace continuam fora do
  conector genérico.
