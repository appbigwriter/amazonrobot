# Worker agents — status por observação na qualidade analítica (SPEC-35)

## Entrega

`assess_series_quality` agora retorna `statuses` na ordem das observações,
além da classificação agregada. A revisão consegue distinguir quais entradas
estão `available`, `estimated`, `stale`, `partial`, `missing` ou
`not_calculable`, sem promover a série a pronta.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O resultado não interpreta frescor por timestamp nem calcula cobertura
estatística; apenas preserva estados fornecidos pelo chamador.
