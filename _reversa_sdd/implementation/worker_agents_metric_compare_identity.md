# Worker agents — identidade no comparador de métricas (SPEC-05)

## Entrega

- `metrics.compare` rejeita `MetricResult` com nome vazio/não textual antes de
  verificar currency e compatibilidade.
- Isso cobre resultados construídos diretamente, além da validação já feita em
  `calculate`, evitando comparação sem identidade.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-05 — métricas rastreáveis | reforçado | comparador nunca retorna delta para resultado sem nome |
| US-12-01 — exibir indicadores rastreáveis | reforçado | identidade é barreira anterior à apresentação/comparação |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
24 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
191 passed
```

## Limitações e revisão

- A validação não resolve aliases nem consulta registry automaticamente.
- Nenhuma integração externa foi chamada.
