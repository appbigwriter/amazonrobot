# Worker agents — qualidade preservada no comparador de métricas (SPEC-05)

## Entrega

`metrics.compare` agora impede que resultados `unavailable` ou
`not_calculable` com valor residual sejam promovidos a `compared`. Quando uma
entrada é `estimated`, o delta permanece `estimated` com caveat explícito.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O comparador não recalcula qualidade da fonte; apenas respeita status
declarados no `MetricResult` e não acessa serviços externos.
