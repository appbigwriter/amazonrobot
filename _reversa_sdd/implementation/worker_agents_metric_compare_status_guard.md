# Worker agents — status prevalece no comparador de métricas (SPEC-05)

## Entrega

`compare_metric` agora bloqueia observações marcadas `missing` ou
`not_calculable` mesmo quando carregam um valor residual. O resultado fica
`missing` com `incomplete_period`; nenhum número residual é promovido a
comparação disponível.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O módulo não corrige a fonte que produziu o status inconsistente nem consulta
serviços externos; a observação precisa ser atualizada pelo chamador.
