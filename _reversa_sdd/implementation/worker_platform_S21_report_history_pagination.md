# Worker Platform S21 — histórico de relatórios paginado

## Escopo

Endurecimento de `/api/reports/history` para evitar retorno ilimitado e tornar a cobertura de relatórios coerente quando há avisos de fonte.

## Implementado

- `WorkerPlatform.report_history` aceita `limit` bounded de 1–100 e `cursor` não negativo.
- A rota HTTP expõe os mesmos parâmetros com validação FastAPI (`422` para valores fora do contrato).
- Resposta inclui `total` e `next_cursor` preservando o isolamento contextual do repositório.
- Cobertura agregada é `partial` quando qualquer relatório da coleção tem warnings; cada item mantém sua cobertura individual.

## Verificação

- `python -m pytest -q tests/test_report_export_metadata.py tests/test_report_export_api.py tests/test_report_compare_api.py` — 6 passed.
- Cobertura inclui paginação, limite inválido, cursor inválido, isolamento e auditoria de histórico.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

- Nenhuma migração ou escrita Amazon/Supabase foi necessária.
- A ordenação segue `collected_at`/ID descendente e permanece determinística.
