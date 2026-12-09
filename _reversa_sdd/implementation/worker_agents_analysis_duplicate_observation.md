# Worker agents — duplicata exata em séries analíticas (SPEC-35)

## Entrega

`assess_series_quality` identifica repetição da mesma métrica, escopo, período
fonte e timestamp de observação e adiciona `duplicate_observation` às lacunas.
Uma atualização da mesma fonte com `observed_at` diferente é preservada como
revisão e marca `source_revised`, mantendo a série inconclusiva até seleção de
uma versão; observações de fontes distintas continuam distinguíveis por
`source_ref`.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A regra não deduplica automaticamente nem resolve revisões de fonte; o
chamador deve decidir qual observação preservar.
