# Worker Platform — S22 report comparison audit

## Entrega

`POST /api/reports/compare` agora registra `report:compare` após validar o contexto e as referências de evidência. A auditoria contém somente status, quantidade de evidências e o fato de causalidade não ser afirmada; baseline/current e valores não são copiados para a trilha.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_report_export_metadata.py`

## Verificação

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py tests/test_result_reports.py
17 passed, 194 warnings in 1.34s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma integração externa foi executada.
