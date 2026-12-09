# Worker agents — ordem determinística de referências analíticas (SPEC-35)

## Entrega

`_refs` agora ordena entradas fornecidas como `set` antes de validar e
deduplicar. Listas e tuplas preservam a ordem declarada. Baselines e análises
repetidas deixam de depender da ordem arbitrária de iteração do conjunto.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A ordenação é lexical e não interpreta versões, datas ou prioridade de
referências; fontes e autorizações continuam responsabilidade do chamador.
