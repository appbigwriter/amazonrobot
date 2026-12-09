# Worker agents — guards do comparador de métricas (SPEC-05)

## Entrega

`metrics.compare` agora exige `MetricResult` em ambos os lados e valida valores
presentes como números finitos antes de calcular o delta. Shapes incorretos e
`NaN`/infinito retornam códigos estáveis (`metric_results_invalid` e
`metric_value_invalid`) em vez de exceções internas ou resultado enganoso.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O comparador permanece observacional: não alega causalidade, não faz FX e não
consulta Amazon, Supabase ou qualquer serviço externo.
