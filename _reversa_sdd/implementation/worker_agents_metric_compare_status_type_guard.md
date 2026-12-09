# Worker agents — tipo do status no comparador métrico (SPEC-05)

## Entrega

`metrics.compare` agora exige status textual em ambos os `MetricResult` antes
dos gates de qualidade. Status como lista/dicionário retorna
`metric_status_invalid`, sem vazar erro de membership ou classificar resultado.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O comparador valida o tipo, mas não impõe um vocabulário completo de status a
`MetricResult` manual; estados conhecidos são tratados explicitamente.
