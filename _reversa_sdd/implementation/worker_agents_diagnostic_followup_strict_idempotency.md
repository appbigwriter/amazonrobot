# Worker agents — idempotência estrita de follow-up diagnóstico (SPEC-13 / SPEC-25)

## Entrega

- `prepare_diagnostic_follow_up` ganhou `strict_payload` opcional.
- Com o modo estrito, repetir o mesmo `follow_up_key` só deduplica quando
  owner, próxima ação e perguntas são idênticos; divergências retornam
  `follow_up_payload_conflict`.
- O retorno identifica `follow_up_validation: strict|legacy`; o modo legado
  preserva a deduplicação histórica.
- Nenhum follow-up é despachado automaticamente e nenhuma fonte externa é
  acessada.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-03 — acompanhar plano e bloqueios | reforçado | retry estrito não substitui perguntas ou responsável silenciosamente |
| US-25-03 — orquestrar próximos passos | reforçado | conflito de payload é explícito e idempotência permanece segura |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
55 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
153 passed
```

## Limitações e revisão

- `strict_payload` é opt-in para compatibilidade com consumidores legados;
  chamadores que exigem retry determinístico devem habilitá-lo.
- O guard verifica apenas o payload local do follow-up e não executa tarefas,
  notificações, chamadas Amazon, Supabase ou LLM.
