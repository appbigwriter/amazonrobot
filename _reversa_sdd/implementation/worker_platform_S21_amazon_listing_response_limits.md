# Worker Platform — S21 Amazon listing response limits

## Escopo

Validação adicional de respostas Listings Items read-only para impedir shape
inconsistente de avançar à persistência.

## Implementado

- SKU retornado com mais de 200 caracteres é rejeitado como
  `amazon_invalid_listing_shape`.
- Status em lista vazia é rejeitado como `amazon_invalid_status`; listas
  válidas continuam exigindo strings não vazias.
- O limite é aplicado antes da deduplicação/persistência de páginas.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest -q tests/test_amazon_read.py tests/test_amazon_schema.py tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_status_api.py` — 51 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

O conector continua read-only e depende de capacidade SP-API autorizada para
qualquer consulta real.
