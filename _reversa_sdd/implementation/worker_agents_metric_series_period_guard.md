# Worker agents — período na média de séries métricas (SPEC-05)

## Entrega

`MetricSeries.average` agora valida chaves de período antes de agregar, mesmo
quando `values` foi mutado diretamente. Período vazio/não textual retorna
`metric_period_invalid`; valores ausentes continuam fora da média.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O módulo valida apenas presença textual da chave; não interpreta calendário,
timezone ou continuidade entre períodos.
