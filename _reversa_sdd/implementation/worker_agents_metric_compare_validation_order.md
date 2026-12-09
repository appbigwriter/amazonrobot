# Worker agents — ordem dos gates do comparador métrico (SPEC-05)

## Entrega

`metrics.compare` valida valores finitos imediatamente após a identidade dos
resultados, antes de retornar bloqueios de escopo, moeda ou métrica. Um valor
inválido não é mascarado por uma incompatibilidade secundária.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O comparador continua local e observacional; não corrige valores nem consulta
fontes externas.
