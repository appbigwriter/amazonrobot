# Worker agents — validação de inputs parciais de métricas (SPEC-05)

## Entrega

`calculate` agora valida e normaliza qualquer numerador/denominador presente
antes de retornar `unavailable` por input ausente. `NaN`, infinito, bool e
texto inválido não são carregados silenciosamente no resultado parcial.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Ausência continua distinta de zero e não produz cálculo; nenhuma fonte externa
é consultada para preencher o input faltante.
