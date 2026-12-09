# Worker agents — shape seguro da série métrica (SPEC-05)

## Entrega

`MetricSeries.put` e `average` agora validam que `values` permanece um mapa.
Substituição direta por lista/objeto retorna `metric_series_invalid`, evitando
exceções internas e resultados não auditáveis.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O mapa continua público por compatibilidade; o guard não substitui
encapsulamento ou persistência transacional.
