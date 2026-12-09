# Worker agents — leitura segura do dicionário de métricas (SPEC-05)

## Entrega

`MetricDictionary.require_compatible` valida o objeto encontrado no registro
antes de acessar campos. Mutação direta para shape inválido retorna
`metric_definition_invalid` em vez de vazar `AttributeError`.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O registro permanece em memória e público por compatibilidade; o guard evita
exceções indevidas, mas não substitui encapsulamento/persistência transacional.
