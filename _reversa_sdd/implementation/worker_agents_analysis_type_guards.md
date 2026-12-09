# Worker agents — guards de tipos em análise e métricas (SPEC-05 / SPEC-35)

## Entrega

Status e direção agora exigem texto antes de membership checks. Valores como
lista/dicionário deixam de vazar `TypeError` e retornam os códigos contratuais
`metric_status_invalid`, `observation_status_invalid` ou `direction_invalid`.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Somente validação local; não há consulta a fontes Amazon/Supabase, inferência
causal, persistência ou mutação externa.
