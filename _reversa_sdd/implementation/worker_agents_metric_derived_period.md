# Worker agents — período compatível em métricas derivadas (SPEC-05)

## Entrega

`derive_metric` agora exige que numerador e denominador pertençam ao mesmo
período normalizado. Janelas distintas retornam `blocked` com
`incompatible_period`, preservando inputs e evidências sem fabricar uma razão
entre períodos incompatíveis.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O módulo não reamostra períodos nem faz alinhamento temporal; o chamador deve
fornecer observações equivalentes. Nenhuma API externa é consultada.
