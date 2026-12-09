# Worker Platform — S21 integration status error redaction

## Escopo

Redaction do código de erro de checkpoint exposto em
`GET /api/integrations/status`.

## Implementado

- Códigos válidos são limitados a 100 caracteres alfanuméricos e
  `._:-`.
- Mensagens arbitrárias, vazias ou com conteúdo potencialmente sensível são
  substituídas por `sync_failed`.
- A mesma forma segura é usada na resposta e no metadata de auditoria.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_integration_status_api.py`

## Verificação

- `python -m pytest -q tests/test_integration_status_api.py tests/test_amazon_import_api.py tests/test_amazon_import_resumption.py tests/test_amazon_read.py tests/test_amazon_schema.py` — 60 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

Status e sincronização permanecem read-only; nenhuma consulta Amazon real foi
executada.
