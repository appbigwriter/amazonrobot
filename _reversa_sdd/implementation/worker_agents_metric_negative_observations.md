# Worker agents — valores negativos em observações métricas (SPEC-05)

## Entrega

`MetricObservation` genérica agora aceita valores negativos finitos, necessários
para contribuição, variações e deltas. Ainda rejeita bool, texto não numérico,
`NaN` e infinito. Contratos de receita/custos continuam impondo não
negatividade em `calculate_margin`.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O módulo não decide se o sinal é válido para uma métrica específica; isso deve
ser definido no dicionário/domínio da métrica. Nenhuma API externa é acessada.
