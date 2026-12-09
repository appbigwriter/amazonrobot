# Worker agents — contexto preservado em métricas indisponíveis (SPEC-05)

## Entrega

`calculate` agora normaliza `scope` e `source` com `strip` e os preserva no
campo `inputs` mesmo quando numerador/denominador estão ausentes. O estado
`unavailable` continua explícito e não transforma ausência em zero.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Contexto é apenas textual e fornecido pelo chamador; não há resolução de IDs,
checagem de autorização ou consulta a fontes externas.
