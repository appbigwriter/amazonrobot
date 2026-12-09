# Worker Platform — S21 report preview/import audit

## Entrega

As rotas de relatório agora registram eventos mínimos e contextuais:

- `report:preview` guarda checksum e contagem, sem linhas CSV.
- `report:import` guarda checksum, contagem, nome/evidence ref opaca e status (`imported`/`duplicate`).

Autorização e validação do parser continuam ocorrendo antes da auditoria; nenhum conteúdo bruto é copiado para a trilha.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_report_export_metadata.py`

## Verificação

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py tests/test_report_import.py tests/test_result_reports.py
26 passed, 194 warnings in 1.12s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma operação Amazon/Supabase foi executada.
