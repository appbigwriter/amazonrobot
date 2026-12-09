# Worker agents — identidade no cálculo de métrica (SPEC-05)

## Entrega

- `metrics.calculate` exige nome textual não vazio e remove espaços externos
  antes de formar `MetricResult`.
- Input sem identidade falha com `metric_name_invalid`, sem criar resultado
  órfão ou alegação de cálculo.
- Cálculos válidos, ausência de input e divisão por zero preservam estados
  existentes.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-05 — métricas rastreáveis | reforçado | todo resultado calculado possui identidade não vazia |
| US-12-01 — exibir indicadores rastreáveis | reforçado | nome é validado antes de apresentar valor/fórmula |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
24 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
191 passed
```

## Limitações e revisão

- O nome não é validado contra catálogo global; registry e camada superior
  continuam responsáveis por semântica/fórmula.
- Nenhuma integração externa foi executada.
