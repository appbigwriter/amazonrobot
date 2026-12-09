# Worker Platform S21 — página PostgreSQL do histórico de relatórios

## Escopo

Completar a paginação de `/api/reports/history` no repositório, evitando carregar todas as evidências em memória antes de aplicar `limit`/`cursor`.

## Implementado

- `PostgresPersistence.list_evidences_page` executa contagem, indicador contextual de warnings e página `LIMIT/OFFSET` em consultas filtradas por operação, conta, marketplace e `source_type`.
- `WorkerPlatform.report_history` usa a página PostgreSQL quando disponível e mantém fallback compatível com repositórios de teste.
- A resposta preserva `total`, `next_cursor`, cobertura agregada e redaction já existente.

## Verificação

- `python -m pytest -q tests/test_persistence.py tests/test_report_export_metadata.py tests/test_report_export_api.py` — 8 passed.
- Roundtrip PostgreSQL valida página, cursor, warnings parciais e isolamento em outro contexto.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração foi necessária; a consulta usa a tabela contextual de evidências existente.
- Não há mutação Amazon/Supabase neste fluxo.
