# Worker agents — períodos válidos em séries de métricas (SPEC-05)

## Entrega

- `MetricSeries.put` exige período textual não vazio e remove apenas espaços
  externos antes de persistir a chave.
- Valores inválidos continuam falhando antes de mutar a série; atualizar uma
  chave de período existente permanece operação explícita e determinística.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-05 — métricas rastreáveis | reforçado | histórico não recebe chaves `None`/vazias ou não textuais |
| US-12-01 — exibir indicadores rastreáveis | reforçado | período preservado como chave textual estável |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
24 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
191 passed
```

## Limitações e revisão

- O módulo não interpreta calendário/timezone nem valida ordenação de períodos;
  apenas garante identidade textual não vazia.
- Nenhuma integração externa foi chamada.
