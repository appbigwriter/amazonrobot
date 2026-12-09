# Worker Platform — S22 report download audit

## Entrega

Fechei o critério de trilha do download de exportações: após autorização, escopo e expiração serem revalidados, `GET /api/exports/{export_id}` registra `export:download` com ator, tipo, export id e validade. O payload exportado continua protegido por `no-store` e não inclui credenciais; downloads negados/expirados não recebem um evento de sucesso.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_report_export_api.py`

## Verificação

```text
python -m pytest -q tests/test_report_export_api.py tests/test_report_export_metadata.py tests/test_report_exports.py
10 passed, 194 warnings in 2.96s
python -m compileall -q src/team_amazon tests
git diff --check
```

O teste de API PostgreSQL validou download, expiração, idempotência, redaction, isolamento e o novo evento de auditoria. Avisos são depreciações do FastAPI/Python; nenhuma integração Amazon foi executada.
