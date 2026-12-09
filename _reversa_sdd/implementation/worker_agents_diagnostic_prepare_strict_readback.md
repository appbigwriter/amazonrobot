# Worker agents — preparação diagnóstica com readback estrito (SPEC-13 / SPEC-25)

## Entrega

- `prepare_review` ganhou `strict_evidence` opcional e retorna
  `evidence_validation: strict|legacy`.
- No modo estrito, as referências de fatos e hipóteses são validadas antes de
  o review poder retornar `ready_for_review`: identidade, status utilizável,
  escopo e presença de `evidence_records` são obrigatórios.
- Readback ausente ou arquivado falha fechado na preparação, antecipando o
  bloqueio em vez de permitir uma resolução fictícia posterior.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | review estrito valida fontes antes da investigação avançar |
| US-25-03 — orquestrar investigação | reforçado | estado pronto só é emitido com readback local utilizável |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
60 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
158 passed
```

## Limitações e revisão

- O modo estrito é opt-in para preservar reviews legados; o chamador deve
  fornecer `evidence_records` locais.
- A preparação continua pura e sem chamadas Amazon, Supabase, LLM ou mutações.
