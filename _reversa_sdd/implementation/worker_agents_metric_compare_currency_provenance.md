# Worker agents — moeda preservada na comparação de métricas (SPEC-05)

## Entrega

`metrics.compare` agora inclui `current_currency` e `previous_currency` nos
`inputs` do resultado, inclusive quando a comparação fica bloqueada. A revisão
consegue verificar a compatibilidade usada sem recuperar parâmetros externos.

## Verificação

- `python -m pytest -q tests/test_metrics.py tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

Moedas continuam códigos textuais validados; não há conversão cambial, fonte
externa ou alegação de resultado comercial.
