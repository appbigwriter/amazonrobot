# Worker agents — identidade normalizada na comparação de métricas (SPEC-05)

## Entrega

`metrics.compare` normaliza `MetricResult.name` localmente antes de comparar
identidade. Resultados construídos manualmente com espaços externos deixam de
ser classificados como métricas incompatíveis; o objeto original não é
mutado, e o resultado usa o nome canônico.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A comparação continua limitada a moeda textual compatível e diferença
observada; não há inferência causal, FX ou acesso a integrações externas.
