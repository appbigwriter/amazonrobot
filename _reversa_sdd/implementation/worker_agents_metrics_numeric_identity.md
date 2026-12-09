# Worker agents — contratos numéricos e identidade de métricas (SPEC-05)

## Entrega

- `metrics.calculate`, `MetricSeries` e `calculate_margin` rejeitam bool,
  texto, NaN e infinito sem mutar estado ou produzir cálculo falso.
- `compare` bloqueia resultados com nomes de métrica diferentes antes de
  comparar valores.
- Custos e receita preservam `Decimal`, zero observado e margem estimada por
  custos faltantes; apenas inputs inválidos falham.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-05 — métricas rastreáveis | reforçado | valores inválidos não viram zero/delta silencioso |
| US-16-03 — acompanhar gasto e ajustes | reforçado | comparação de métricas distintas é bloqueada |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
23 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
190 passed
```

## Limitações e revisão

- O módulo não resolve unidades, aliases ou câmbio; esses metadados continuam
  responsabilidade dos contratos superiores.
- Nenhuma integração externa ou mutação foi executada.
