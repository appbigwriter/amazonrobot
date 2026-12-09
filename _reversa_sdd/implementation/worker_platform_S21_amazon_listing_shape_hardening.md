# Worker Platform — S21 Amazon listing shape hardening

## Escopo

Hardening adicional do conector Listings Items read-only e da configuração de
endpoint. Nenhuma chamada Amazon real foi realizada.

## Implementado

- `AmazonSettings.from_env` rejeita endpoint não-string com
  `amazon_endpoint_not_allowed`, sem levantar erro interno de atributo.
- Itens de listing rejeitam `attributes` que não sejam objeto JSON, evitando
  que a camada de requisitos trate listas ou escalares como atributos.
- Casos permanecem fail-closed e não enviam credenciais quando a validação
  local falha.

## Arquivos

- `src/team_amazon/amazon_read.py`
- `tests/test_amazon_read.py`

## Verificação

- `python -m pytest -q tests/test_amazon_read.py tests/test_amazon_schema.py tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_status_api.py` — 48 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Credenciais, disponibilidade e contrato efetivo do SP-API continuam
dependentes de capacidade externa autorizada; o conector segue sem escrita.
