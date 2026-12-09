# Worker agents — período nos resultados métricos derivados (SPEC-05)

## Entrega

`DerivedMetric.inputs` agora preserva os períodos usados no numerador,
denominador, current e previous. A revisão pode conferir a janela exata junto
à fórmula, valores e evidências; períodos incompatíveis continuam bloqueados
em derivações.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Períodos são identificadores textuais normalizados; o módulo não reamostra,
agrega ou consulta uma fonte externa.
