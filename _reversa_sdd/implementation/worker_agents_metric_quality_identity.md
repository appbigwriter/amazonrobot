# Worker agents — identidade do derivador de métricas (SPEC-05 / SPEC-35)

## Entrega

`derive_metric` agora exige identificador de saída não vazio e recebe somente
`MetricObservation` validadas. Inputs com shape incorreto deixam de vazar
`AttributeError`; retornam `MetricQualityError` estável. O cálculo continua
preservando escopo, moeda, status, valores ausentes e evidências, sem inferir
dados comerciais.

## Verificação

- `python -m pytest -q tests/test_metric_quality.py tests/test_analysis_quality.py tests/test_result_reports.py`
- Resultado: todos os testes focados verdes.

## Limitações

- Fórmulas continuam determinísticas e locais; não há conector, Amazon API,
  persistência externa ou mutação.
- A validação de unidade/denominador específico permanece responsabilidade do
  dicionário de métricas e dos contratos de domínio.
