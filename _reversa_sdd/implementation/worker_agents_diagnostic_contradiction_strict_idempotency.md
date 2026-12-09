# Worker agents — idempotência estrita de contradição diagnóstica (SPEC-13 / SPEC-25)

## Entrega

- `resolve_contradiction` ganhou `strict_payload` opcional.
- Retry estrito com fato selecionado, justificativa e evidências idênticos é
  deduplicado sem incrementar a versão.
- Payload divergente retorna `contradiction_payload_conflict`; o modo legado
  mantém `contradiction_already_resolved`.
- O retorno informa `contradiction_resolution_validation: strict|legacy` e
  conserva validação de contexto, versão e evidência por fato conflitante.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | resolução de conflito não é sobrescrita em retry divergente |
| US-13-04 — encerrar/reabrir com evidência | reforçado | retry idêntico é idempotente e mantém versão/auditoria |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
57 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
155 passed
```

## Limitações e revisão

- `strict_payload` é opt-in por compatibilidade; `strict_evidence` permanece
  independente e pode ser combinado.
- Retry estrito revalida referências presentes no snapshot atual antes de
  deduplicar e nunca chama Amazon, Supabase ou LLM.
