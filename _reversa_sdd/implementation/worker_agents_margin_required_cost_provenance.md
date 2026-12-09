# Worker agents — requisitos de custo no resultado de margem (SPEC-33)

## Entrega

`calculate_margin` agora preserva `required_costs` no payload de `inputs` em
resultados calculados, estimados e indisponíveis. A revisão consegue distinguir
um custo não fornecido de um custo que nunca foi exigido pelo chamador.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Os requisitos são declarados pelo chamador; o módulo não infere custos,
impostos, FX ou lucro e não executa mutações externas.
