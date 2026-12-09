# Worker Platform — S22 export access audit

## Entrega

As rotas de acesso a exportação agora registram a leitura autorizada de arquivo (`export:download`) e de metadados (`export:metadata-read`). A auditoria mantém apenas tipo, validade e referência opaca do export; não inclui o relatório, período bruto ou dados redigidos. Escopo, autorização e expiração continuam sendo verificados antes do evento de sucesso.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_report_export_api.py`
- `tests/test_report_export_metadata.py`

## Verificação

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py
10 passed, 194 warnings in 0.89s
python -m compileall -q src/team_amazon tests
git diff --check
```

O contrato TestClient cobre ambas as rotas com repositório fake; o teste PostgreSQL de exportação existente continua cobrindo persistência, escopo, idempotência, redaction e expiração. Nenhuma integração externa foi executada.
