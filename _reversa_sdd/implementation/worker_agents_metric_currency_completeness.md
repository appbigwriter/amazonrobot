# Worker agents — completude de moeda em métricas derivadas (SPEC-05)

## Entrega

`derive_metric` agora exige igualdade exata de moeda entre numerador e
denominador. Ausência de moeda em apenas uma entrada não é tratada como
compatível com uma moeda declarada; o resultado fica `blocked` com
`incompatible_currency`.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Métricas unitless devem declarar `currency=None` nas duas entradas. O módulo
não faz conversão cambial nem infere moeda ausente.
