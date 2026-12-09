# Worker agents — gates prévios do relatório analítico (SPEC-21 / SPEC-35)

## Entrega

`build_comparison_report` agora valida `metric_ref` e `confounders` antes de
avaliar qualidade da série. Inputs inválidos não são aceitos silenciosamente
quando baseline/current estão ausentes, stale ou incompatíveis. Confounders
válidos são normalizados e deduplicados.

## Verificação

- `python -m pytest -q tests/test_result_reports.py tests/test_analysis_quality.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O relatório continua observacional e não atribui causalidade; não consulta
fontes externas nem executa ações Amazon/Ads.
