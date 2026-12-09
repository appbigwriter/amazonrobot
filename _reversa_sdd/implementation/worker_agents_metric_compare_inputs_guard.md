# Worker agents — shape dos inputs no comparador métrico (SPEC-05)

## Entrega

`metrics.compare` agora exige `inputs` como mapa em ambos os resultados. Shapes
como lista ou objeto inválido retornam `metric_inputs_invalid`, evitando que o
comparador ignore contexto e escopo silenciosamente.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O contrato não valida chaves opcionais além de `scope`; o restante do payload é
preservado como fornecido e nenhuma fonte externa é consultada.
