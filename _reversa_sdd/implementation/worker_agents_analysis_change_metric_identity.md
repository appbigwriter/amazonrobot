# Worker agents — identidade de métrica em comparação de mudanças (SPEC-35)

## Entrega

- `evaluate_change` valida `metric_id` presente nos snapshots contra o
  `metric_ref` solicitado.
- Snapshots com métricas diferentes ou divergentes retornam
  `inconclusive/incompatible_metric`, sem calcular uma conclusão suportada.
- Identidade não textual ou estrutura não serializável falha com
  `metric_identity_invalid`; snapshots legados sem `metric_id` continuam
  compatíveis.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | delta só compara observações da mesma métrica declarada |
| US-16-04 — relacionar experimento e decisão | reforçado | mismatch exige alinhar identidade antes da decisão |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py
9 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
173 passed
```

## Limitações e revisão

- A função não resolve aliases de métrica nem consulta catálogo; compara apenas
  os IDs explicitamente fornecidos.
- Resultado continua observacional e não causal; nenhum sistema externo é
  chamado ou alterado.
