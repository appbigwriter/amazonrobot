# Worker agents — fonte preservada na comparação de métricas (SPEC-05)

## Entrega

`metrics.compare` agora preserva `source` dos resultados current/previous nos
inputs do delta. Fontes diferentes não são incompatibilidade por si só, mas
contextos não textuais retornam `metric_context_invalid`.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O comparador não reconcilia revisões de fonte nem valida autenticidade; apenas
preserva os identificadores fornecidos.
