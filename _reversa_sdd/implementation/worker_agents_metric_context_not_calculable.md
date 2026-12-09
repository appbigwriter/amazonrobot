# Worker agents — contexto em métrica não calculável (SPEC-05)

## Entrega

`calculate` preserva `scope` e `source` normalizados no estado
`not_calculable` quando o denominador é zero. A divisão continua bloqueada com
`division_by_zero`; o sistema não substitui o resultado por infinito, zero ou
estimativa.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O contrato não define denominador alternativo nem consulta fontes externas; a
revisão precisa fornecer dados compatíveis antes de calcular.
