# Worker agents — status de observação na avaliação de mudanças (SPEC-35)

## Entrega

`evaluate_change` agora valida `status` quando fornecido e mantém o resultado
inconclusivo para observações `missing`/`not_calculable`, `stale`/`partial` ou
`estimated`. Números presentes não promovem fonte atrasada ou estimada a
conclusão suportada.

## Verificação

- `python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metric_quality.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: suíte focada verde.

## Limitações

O status é aceito como declaração do chamador; o módulo não verifica frescor
contra fonte externa nem executa atualização automática.
