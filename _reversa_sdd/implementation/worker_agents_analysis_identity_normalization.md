# Worker agents — identidade normalizada na qualidade analítica (SPEC-35)

## Entrega

`assess_series_quality` agora remove espaços externos de `metric_id`, `scope` e
`currency` antes de coletar identidades e avaliar incompatibilidade. Séries
equivalentes por formatação não são bloqueadas, e o resultado expõe valores
canônicos.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_metric_quality.py tests/test_metrics.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

A normalização não interpreta aliases, IDs ou moedas fora do código textual de
três letras maiúsculas; nenhuma fonte externa é consultada.
