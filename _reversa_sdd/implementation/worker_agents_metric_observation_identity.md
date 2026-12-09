# Worker agents — identidade normalizada de observações métricas (SPEC-05)

## Entrega

`MetricObservation` agora normaliza identificador, escopo, período, moeda e
referências de evidência, removendo espaços externos e deduplicando refs.
`compare_metric` e `derive_metric` rejeitam shapes que não sejam observações
validadas com `MetricQualityError` estável. Isso evita comparações incompatíveis
causadas apenas por formatação e não produz valores comerciais novos.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_metrics.py tests/test_platform_runtime.py`
- Resultado: todos os testes focados verdes.

## Limitações

- O contrato mantém moeda em código ISO textual de três letras maiúsculas e
  não executa conversão cambial.
- Nenhuma API, Amazon, Supabase ou LLM é acessada.
