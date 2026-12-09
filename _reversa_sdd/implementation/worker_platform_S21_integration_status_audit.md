# Worker Platform — S21 integration status audit

## Escopo

Contrato de cobertura/progresso em `GET /api/integrations/status`, ligado à
story de conexão e retomada de fonte Amazon. O teste usa repositório mockado e
não acessa a Amazon.

## Implementado

- Reaplica autorização de leitura no contexto consultado.
- Registra `integration:status` com estado, configuração, progresso,
  conectividade e código de erro seguro.
- Não registra `next_token`/cursor opaco nem payloads de evidência.
- Contexto estrangeiro é negado antes de listar evidências, ler checkpoint ou
  consultar saúde do banco.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_integration_status_api.py`

## Verificação

- `python -m pytest -q tests/test_integration_status_api.py tests/test_amazon_import_api.py tests/test_category_requirements_api.py tests/test_amazon_import_resumption.py` — 9 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Disponibilidade real da fonte, credenciais SP-API e sincronização efetiva
continuam condicionadas a capacidade autorizada; nenhum acesso externo foi
executado nesta entrega.
