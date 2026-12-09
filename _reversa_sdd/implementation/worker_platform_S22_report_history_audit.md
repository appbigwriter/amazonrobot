# Worker Platform — S22 report history audit

## Entrega

`GET /api/reports/history` agora registra `report:history` após autorização e consulta contextual. O evento guarda apenas quantidade e cobertura da resposta; linhas, CSV, checksum e dados do relatório permanecem fora da auditoria.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_report_export_metadata.py`

## Verificação

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py
10 passed, 194 warnings in 1.05s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma operação externa foi executada.
