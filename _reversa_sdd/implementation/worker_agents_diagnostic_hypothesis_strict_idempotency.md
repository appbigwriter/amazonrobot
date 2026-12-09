# Worker agents — idempotência estrita de resolução de hipótese (SPEC-13 / SPEC-25)

## Entrega

- `resolve_hypothesis` ganhou `strict_payload` opcional.
- Depois que uma hipótese foi classificada, retry estrito com classificação,
  explicação e evidências idênticas é deduplicado sem incrementar versão.
- Retry estrito divergente retorna `hypothesis_payload_conflict`; não permite
  sobrescrever uma decisão já registrada.
- O retorno informa `hypothesis_resolution_validation: strict|legacy` e mantém
  as barreiras existentes de versão, contexto e evidência.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | decisão já classificada não aceita payload diferente em retry estrito |
| US-13-04 — encerrar/reabrir com evidência | reforçado | resolução não é sobrescrita silenciosamente após readback |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
56 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
154 passed
```

## Limitações e revisão

- `strict_payload` é opt-in para compatibilidade com consumidores legados;
  `strict_evidence` continua independente e pode ser habilitado junto.
- O retry deduplicado depende do `expected_version` atual e não faz chamadas
  externas nem executa ações.
