# Worker agents — presença de moeda em séries analíticas (SPEC-35)

## Entrega

`assess_series_quality` agora bloqueia mistura de observações com moeda
declarada e moeda ausente. Séries totalmente unitless continuam compatíveis;
séries monetárias precisam declarar moeda em todas as observações.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O contrato não infere moeda para métricas unitless nem executa conversão
cambial; o chamador deve fornecer unidade compatível.
