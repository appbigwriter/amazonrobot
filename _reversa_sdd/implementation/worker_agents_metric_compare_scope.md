# Worker agents — escopo no comparador de métricas (SPEC-05)

## Entrega

`metrics.compare` agora lê o escopo textual carregado nos `MetricResult` e
bloqueia comparações com escopos explícitos diferentes usando
`incompatible_scope`. O resultado preserva os escopos comparados para revisão;
resultados sem contexto continuam compatíveis apenas entre si.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Escopo é tratado como identificador textual; autorização e resolução de conta/
marketplace permanecem responsabilidade do serviço. Nenhuma fonte externa é
consultada.
