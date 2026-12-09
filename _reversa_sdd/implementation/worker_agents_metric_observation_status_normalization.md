# Worker agents — status normalizado em observação métrica (SPEC-05)

## Entrega

`MetricObservation` agora remove espaços externos do `status` antes de validar
e armazena o valor canônico. Tipos não textuais e estados desconhecidos ainda
retornam `metric_status_invalid`.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A normalização não traduz sinônimos nem altera qualidade declarada; o modelo
continua sem consultar fonte externa.
