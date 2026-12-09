# Worker agents — status normalizado em análise (SPEC-35)

## Entrega

`assess_series_quality` e `evaluate_change` removem espaços externos do status
antes de validar o vocabulário. Estados válidos permanecem explícitos e
estados desconhecidos continuam rejeitados.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A normalização é apenas textual; não traduz sinônimos nem verifica frescor em
fonte externa.
