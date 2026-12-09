# Worker Platform — S21 — restart estrito na API Amazon

## Escopo

Impedir coerção implícita de strings/números para o parâmetro booleano de
reinício da importação Amazon.

## Implementado

- `AmazonImportPayload.restart` agora usa `StrictBool`;
- payload com `restart: "yes"` falha com 422 antes de autenticar/invocar o
  serviço de importação;
- chamadas booleanas existentes permanecem compatíveis;
- teste confirma ausência de chamadas e auditoria em payload inválido.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_amazon_import_api.py`

## Verificação

- `python -m pytest tests/test_amazon_import_api.py tests/test_amazon_import_resumption.py -q` — 15 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_api.py tests/test_amazon_import_resumption.py` — OK.
- `git diff --check` — OK.

## Pendências

- Chamadas internas também validam o tipo em `WorkerPlatform.import_amazon`.
