# Worker agents — projeção de dispatch em caso terminal (SPEC-06 / SPEC-13 / SPEC-25)

## Entrega

- `prepare_case_dispatch` retorna `status: terminal` para casos `completed` ou
  `cancelled`, sem IDs dispatchable, mesmo se o snapshot trouxer tarefa pronta.
- A projeção terminal informa `authorization_required: false` e mantém
  `external_mutation: not_executed`; nenhum executor é chamado.
- O modo estrito continua reportado por `evidence_validation` quando solicitado.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-03 — acompanhar plano e bloqueios | reforçado | caso terminal não expõe trabalho executável |
| US-25-03 — orquestrar próximos passos | reforçado | projeção não contorna lifecycle para dispatch |

## Testes

```text
python -m pytest -q tests/test_case_lifecycle.py tests/test_diagnostic_review.py
63 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
161 passed
```

## Limitações e revisão

- A função continua uma projeção local; execução de tarefas permanece fora do
  módulo e requer reabertura explícita.
- Não houve chamadas Amazon, Supabase ou LLM.
