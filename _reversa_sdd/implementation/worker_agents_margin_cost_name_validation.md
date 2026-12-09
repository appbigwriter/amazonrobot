# Worker agents — nomes de custos na margem (SPEC-05 / SPEC-33)

## Entrega

- `calculate_margin` rejeita chaves de custo vazias/não textuais com
  `cost_name_invalid`.
- `required_costs` exige tupla de nomes não vazios e é deduplicado/aparado de
  forma determinística.
- Valores válidos, custos faltantes e status `estimated` preservam o contrato
  anterior e a distinção entre ausência e zero.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-05 — métricas rastreáveis | reforçado | margem não perde identidade de custo por chave inválida |
| US-18-02 — compor modelo de custos | reforçado | requisitos de custo têm nomes auditáveis antes do cálculo |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
24 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
191 passed
```

## Limitações e revisão

- O módulo não classifica custos por política nem infere custo ausente; apenas
  valida identidade textual.
- Nenhuma integração externa foi executada.
