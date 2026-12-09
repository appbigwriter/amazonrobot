# Worker agents — identidade da métrica em séries analíticas (SPEC-35)

## Entrega

- `assess_series_quality` agora coleta `metric_ids` e bloqueia série com mais
  de uma métrica por `incompatible_metric`.
- A resposta preserva `metric_ids` ordenados para auditoria e comparação.
- Escopo, moeda, status, cobertura parcial e ausência de causalidade continuam
  sendo avaliados como antes.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | séries não misturam métricas distintas silenciosamente |
| US-16-04 — relacionar experimento e decisão | reforçado | comparação exige identidade de métrica compatível |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py
8 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
172 passed
```

## Limitações e revisão

- A checagem usa o `metric_id` fornecido; não resolve aliases de catálogo nem
  consulta fonte externa.
- Séries de uma métrica ainda podem ficar inconclusivas por status, período,
  moeda ou escopo incompatível.
