# Worker Platform — S21 integration status context binding

## Escopo

Correção contextual do status de integração Amazon. A presença de variáveis de
ambiente não basta para declarar uma fonte configurada para outro seller ou
marketplace.

## Implementado

- `amazon.configured` só é `true` quando todos os valores necessários existem
  e seller/marketplace coincidem com o contexto autorizado.
- Mismatch retorna `configured=false` sem expor qualquer valor de ambiente.
- Auditoria existente continua registrando apenas metadata segura.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_integration_status_api.py`

## Verificação

- `python -m pytest -q tests/test_integration_status_api.py tests/test_amazon_import_api.py tests/test_amazon_import_resumption.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 52 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Disponibilidade e autorização efetiva da SP-API continuam externas; nenhum
acesso Amazon real foi realizado.
