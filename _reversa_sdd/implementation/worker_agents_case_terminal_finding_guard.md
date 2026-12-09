# Worker agents — barreira de findings em caso terminal (SPEC-06 / SPEC-13)

## Entrega

- `record_finding` agora rejeita casos `completed` ou `cancelled` com
  `case_terminal`.
- Uma hipótese resolvida não pode ser reclassificada após encerramento sem
  passar por `reopen_case`, preservando versão, resolução e auditoria.
- O vínculo de evidência segue separado e pode documentar recorrência em caso
  concluído; isso não altera a decisão histórica.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | finding tardio não altera caso terminal |
| US-13-04 — encerrar e reabrir com evidência | reforçado | nova classificação exige reabertura explícita |

## Testes

```text
python -m pytest -q tests/test_case_lifecycle.py tests/test_diagnostic_review.py
62 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
160 passed
```

## Limitações e revisão

- Evidência de recorrência ainda pode ser vinculada ao caso terminal para
  preparar reabertura, mas não pode alterar hipóteses ou criar tarefas.
- A barreira é local; não acessa Amazon, Supabase ou LLM.
