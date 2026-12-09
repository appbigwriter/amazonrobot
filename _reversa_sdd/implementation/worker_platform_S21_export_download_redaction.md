# Worker Platform S21 — redaction de chave no download de exportação

## Escopo

Revisão do download HTTP de exportações para que metadados de comando não sejam incluídos no snapshot baixado.

## Implementado

- `WorkerPlatform.get_export` remove `idempotency_key` antes de entregar o objeto à rota HTTP.
- Persistência interna permanece inalterada para permitir replay/idempotência e auditoria operacional.
- Listagem e metadados já mantêm o campo fora da resposta; o download agora segue o mesmo contrato.

## Verificação

- `python -m pytest -q tests/test_report_export_api.py tests/test_report_export_metadata.py` — 5 passed.
- Teste PostgreSQL confirma que o download não contém `idempotency_key`.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou mutação externa foi necessária.
- A chave continua disponível apenas no retorno de criação e no armazenamento interno, onde é necessária para idempotência.
