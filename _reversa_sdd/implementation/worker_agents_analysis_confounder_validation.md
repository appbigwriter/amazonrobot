# Worker agents — validação de fatores de confusão (SPEC-35)

## Entrega

- `evaluate_change` rejeita confounders não textuais ou vazios, evitando que
  rótulos inválidos bloqueiem análise por acidente.
- Labels válidos são aparados e deduplicados antes de avaliar a mudança;
  confounders reais continuam mantendo classificação inconclusiva.
- Nenhuma inferência causal é adicionada; a saída continua exigindo revisão.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | fatores inválidos não alteram qualidade de forma silenciosa |
| US-16-04 — relacionar experimento e decisão | reforçado | confounder real segue bloqueando conclusão causal |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py
22 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
186 passed
```

## Limitações e revisão

- O módulo não determina se um confounder é verdadeiro; apenas normaliza o
  rótulo recebido e mantém o resultado inconclusivo.
- Nenhuma fonte externa ou mutação foi acessada.
