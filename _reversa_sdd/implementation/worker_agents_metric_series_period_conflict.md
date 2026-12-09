# Worker agents — colisão de períodos em séries métricas (SPEC-05)

## Entrega

`MetricSeries.average` detecta períodos que colidem após `strip`, evitando que
uma chave criada por mutação direta seja contada como uma observação adicional.
Colisões retornam `metric_period_conflict` antes da média.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A detecção é textual após normalização; não interpreta aliases de calendário,
timezone ou períodos semanticamente sobrepostos.
