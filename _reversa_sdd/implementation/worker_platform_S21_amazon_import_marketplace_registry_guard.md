# Worker Platform — S21 — registry no importador Amazon

## Escopo

Impedir importação para marketplace não suportado pela registry local e manter
fixtures de retomada alinhadas ao contrato realista.

## Implementado

- `import_amazon` consulta `marketplace_defaults` antes de criar o provider;
- marketplace desconhecido falha com `unsupported_marketplace` sem checkpoint
  ou chamada externa;
- fixture de retomada usa `A2Q3Y263D00KWC`, marketplace suportado, preservando
  fail-closed em produção;
- teste verifica provider não criado para marketplace desconhecido.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_capabilities_api.py -q` — 17 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_capabilities_api.py` — OK.
- `git diff --check` — OK.

## Pendências

- Suporte a novos marketplaces exige inclusão explícita na registry local.
