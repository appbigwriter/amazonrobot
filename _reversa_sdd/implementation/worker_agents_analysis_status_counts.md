# Worker agents — contagem de qualidade analítica (SPEC-35)

## Entrega

`assess_series_quality` agora retorna `status_counts` determinístico e
`observation_count`, além da lista de estados. A cobertura pode ser exibida e
auditada sem recontagem pelo consumidor.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

As contagens refletem estados declarados pelo chamador; não estimam suficiência
estatística nem verificam frescor em fonte externa.
