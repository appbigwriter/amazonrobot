# Worker agents — direção observada em análise de mudança (SPEC-35)

## Entrega

- `evaluate_change` agora valida `direction` antes de qualquer retorno de
  compatibilidade.
- Quando a direção esperada diverge do delta observado, o resultado é
  `inconclusive` com `direction_mismatch`, ambas as direções e próxima ação;
  nunca é emitida sustentação falsa.
- A barreira mantém `causal_claim: false` e não infere vendas, atribuição ou
  efeito de intervenção.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | direção contraditória não é marcada como mudança suportada |
| US-16-04 — relacionar experimento e decisão | reforçado | discrepância pede reconciliação antes de decisão |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py
8 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
172 passed
```

## Limitações e revisão

- A comparação continua observacional e não estabelece causalidade; confounders
  mantêm resultado inconclusivo.
- Nenhuma integração ou mutação externa foi executada.
