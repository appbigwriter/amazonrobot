# Worker agents — shape seguro do dicionário métrico (SPEC-05)

## Entrega

`MetricDictionary.register` e `require_compatible` agora validam o mapa
`definitions` antes de operar. Substituição direta por lista/objeto retorna
`metric_dictionary_invalid`, evitando exceções internas.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O dicionário continua em memória e seu mapa público não é encapsulado; o guard
apenas mantém erros estáveis para corrupção local.
