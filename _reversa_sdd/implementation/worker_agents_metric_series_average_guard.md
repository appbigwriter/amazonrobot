# Worker agents — validação na média de séries métricas (SPEC-05)

## Entrega

`MetricSeries.average` agora revalida valores presentes antes de agregar,
mesmo se o mapa público `values` tiver sido alterado diretamente. Ausência
continua fora da média; texto inválido, bool, `NaN` e infinito falham com
`metric_value_invalid`.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A série permanece em memória e não valida periodicidade/duplicidade além da
chave fornecida; nenhuma fonte externa é consultada.
