# Worker agents — chaves de custo normalizadas na margem (SPEC-33 / SPEC-05)

## Entrega

`calculate_margin` agora normaliza espaços externos dos nomes de custos antes
de verificar `required_costs`. Assim, um custo fornecido como `" cost "` não é
silenciosamente considerado ausente quando a exigência é `"cost"`.
Colisões após normalização retornam `cost_name_conflict`, evitando escolher um
valor arbitrariamente.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O cálculo usa apenas custos explicitamente fornecidos; não infere impostos,
FX, frete ou lucro e não executa mutações Ads/Amazon.
