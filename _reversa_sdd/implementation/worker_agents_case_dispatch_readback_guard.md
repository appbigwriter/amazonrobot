# Worker agents — barreira de readback no dispatch de casos (SPEC-06 / SPEC-13 / SPEC-25)

## Entrega

- `prepare_case_dispatch` agora exige `verified is True` para cada dependência
  concluída antes de liberar uma tarefa dependente.
- Dependências concluídas sem readback ficam em `pending_verification` e usam
  motivo explícito `dependency_verification_pending`; não viram trabalho
  dispatchable.
- Um caso formado apenas por tarefas concluídas sem verificação retorna
  `waiting_verification`, não `completed`.
- A função continua sendo apenas uma projeção local autorizável: não executa
  tarefas, não chama Amazon/LLM/Supabase e mantém `external_mutation` como
  `not_executed`.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-03 — acompanhar plano e bloqueios | reforçado | dependência sem readback é bloqueio explícito |
| US-25-03 — orquestrar próximo passo | reforçado | plano não libera ação por status `completed` isolado |

## Testes

```text
python -m pytest -q tests/test_case_lifecycle.py
38 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
148 passed
```

## Limitações e revisão

- A guarda depende do campo local `verified`; a confirmação de critério ainda
  deve ser registrada por `verify_case_task`.
- Casos legados sem esse campo em tarefas concluídas passam a aguardar
  verificação, comportamento intencional para evitar falso encerramento.
- Nenhuma mutação externa foi executada.
