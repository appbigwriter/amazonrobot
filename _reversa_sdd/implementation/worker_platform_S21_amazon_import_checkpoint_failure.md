# Worker Platform — S21 Amazon import checkpoint failure handling

## Escopo

Hardening do caminho de importação Listings Items após o fetch, ligado à
retomada de sincronização e preservação de completude. O comportamento é
testado com provider/repositório mockados, sem chamadas Amazon reais.

## Implementado

- Falhas de identidade, persistência de produto, evidência ou checkpoint após
  o fetch agora preservam checkpoint `failed` com cursor da página anterior,
  contagem confirmada e código de erro seguro.
- Evidências de página recebem idempotency key derivada por hash do cursor
  opaco e do conteúdo, evitando duplicação em retry sem persistir o cursor
  bruto na chave.
- A paginação continua parcial/completed conforme `pagination.nextToken`.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest -q tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_sync_service.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 47 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Execução depende de credenciais/capacidade SP-API autorizadas. O fluxo segue
read-only e nenhuma chamada externa foi executada nesta entrega.
