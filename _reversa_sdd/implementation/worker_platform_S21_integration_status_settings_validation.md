# Worker Platform — S21 integration status settings validation

## Escopo

Validação do estado de configuração Amazon exposto pela API, usando o parser
oficial de `AmazonSettings` e sem chamadas externas.

## Implementado

- `GET /api/integrations/status` usa `AmazonSettings.from_env` para validar
  endpoint, credenciais e identificadores.
- `amazon.configured` só é verdadeiro quando a configuração é válida e seller
  e marketplace coincidem com o contexto autorizado.
- Endpoint não permitido e credenciais de outro contexto resultam em
  `configured=false`, sem expor detalhes.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_integration_status_api.py`

## Verificação

- `python -m pytest -q tests/test_integration_status_api.py tests/test_amazon_import_api.py tests/test_amazon_import_resumption.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 59 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

O status continua informativo/read-only; disponibilidade real e autorização
SP-API permanecem dependências externas.
