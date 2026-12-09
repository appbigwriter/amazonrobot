# Worker agents — chaves normalizadas do dicionário de métricas (SPEC-05)

## Entrega

`MetricDictionary` agora normaliza espaços externos das chaves e campos de
definição, evitando registros semanticamente duplicados. `require_compatible`
valida seus argumentos antes do lookup e preserva o erro
`incompatible_metric_definition` para incompatibilidades reais.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O dicionário continua em memória e apenas local; não consulta fontes externas,
não executa publicação e não substitui validação de escopo/autorização do
serviço.
