# Worker agents — contexto normalizado no comparador métrico (SPEC-05)

## Entrega

`metrics.compare` agora remove espaços externos de `scope` e `source` dos
`MetricResult.inputs` antes de comparar/preservar contexto. Resultados manuais
equivalentes por formatação não são bloqueados artificialmente.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Contexto continua textual e fornecido pelo chamador; não há resolução de IDs,
autorização ou consulta externa.
