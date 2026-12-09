# Worker agents — validação de refs e flags em análise (SPEC-35)

## Entrega

- Referências não textuais/vazias não são mais descartadas silenciosamente:
  `evidence_refs_invalid`, `metric_refs_invalid` e `event_refs_invalid` são
  retornados conforme o campo.
- `establish_baseline` exige `history_available` booleano, evitando truthy
  acidental em decisões de cobertura histórica.
- Deduplificação de refs válidas permanece determinística e sem conversão de
  conteúdo.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | inputs inválidos falham antes de qualidade/atribuição |
| US-16-03 — acompanhar gasto e ajustes | reforçado | cobertura histórica não é liberada por flag numérica |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py
14 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
178 passed
```

## Limitações e revisão

- Validação não verifica se refs existem em um repositório; apenas impede
  descarte/normalização silenciosa do input.
- Nenhuma integração externa ou mutação foi executada.
