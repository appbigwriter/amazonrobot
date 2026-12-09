# Worker agents — barreira de tarefas em caso terminal (SPEC-06 / SPEC-13)

## Entrega

- `add_case_task` agora rejeita casos `completed` ou `cancelled` com
  `case_terminal`.
- A inclusão de novo trabalho exige primeiro `reopen_case` (com motivo e
  evidência de recorrência), preservando histórico e controle de versão.
- Nenhuma tarefa é despachada nem mutação externa é executada por este módulo.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-03 — acompanhar plano e bloqueios | reforçado | plano terminal não aceita novos nós fora do lifecycle |
| US-13-04 — encerrar e reabrir com evidência | reforçado | reabertura explícita precede novo trabalho |

## Testes

```text
python -m pytest -q tests/test_case_lifecycle.py tests/test_diagnostic_review.py
61 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
159 passed
```

## Limitações e revisão

- `link_case_evidence` continua permitindo registrar evidência em caso
  concluído para documentar recorrência; a criação de tarefa permanece
  bloqueada até `reopen_case`.
- Validação é local e não acessa Amazon, Supabase ou LLM.
