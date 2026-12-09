# Worker agents — direção normalizada na avaliação analítica (SPEC-35)

## Entrega

`evaluate_change` remove espaços externos de `direction` antes de validar
`up`, `down` ou `flat`. A direção observada continua derivada dos valores e
direções desconhecidas permanecem rejeitadas.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O contrato não traduz sinônimos nem faz inferência causal; apenas normaliza a
forma textual do parâmetro.
