# Worker Platform — S21 Amazon import marketplace identity

## Escopo

Hardening da identidade de listings no importador Amazon read-only, ligado a
contexto de marketplace e retomada segura.

## Implementado

- Cada item importado exige `summaries` como lista não vazia.
- Todos os resumos precisam declarar o `marketplaceId` configurado.
- Listings sem resumo ou com marketplace divergente não são persistidos.
- A falha preserva checkpoint `failed` com `amazon_identity_mismatch`.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_amazon_import_resumption.py`

## Verificação

- `python -m pytest -q tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py tests/test_integration_status_api.py tests/test_category_requirements_api.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 65 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

O importador continua sem escrita externa; consulta SP-API real depende de
capacidade autorizada.
