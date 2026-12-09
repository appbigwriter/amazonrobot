# Worker Platform — S22 report export metadata

## Entrega

Corrigi o contrato de metadados de exportação de relatórios. O endpoint agora preserva `report_id`, período e cobertura definidos no relatório aninhado (antes a cobertura era procurada no nível errado e retornava `complete` indevidamente). Também informa `causal_claim` e `external_mutation=false`, mantendo o conteúdo bruto apenas no download autorizado e temporário.

## Arquivos

- `src/team_amazon/api_service.py`
- `tests/test_report_export_metadata.py`

## Verificação

```text
python -m pytest -q tests/test_report_export_metadata.py tests/test_report_exports.py
9 passed in 0.53s
python -m compileall -q src/team_amazon tests
git diff --check
```

O teste usa um repositório fake para validar a camada pública sem Supabase/Amazon; o teste PostgreSQL existente de exportação permanece responsável por escopo, idempotência, redaction e expiração.
