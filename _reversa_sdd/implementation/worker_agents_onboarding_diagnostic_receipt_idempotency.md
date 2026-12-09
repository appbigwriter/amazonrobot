# Worker agents — idempotência estrita de recibo diagnóstico (SPEC-11)

## Entrega

- `record_diagnostic_preparation` ganhou `strict_payload` opcional.
- Repetições do mesmo `command_id` continuam idempotentes quando status,
  lacunas, alternativa, contexto e produtos coincidem.
- Replay estrito com payload divergente retorna `diagnostic_payload_conflict`,
  evitando trocar silenciosamente o resultado persistido.
- Status e contexto são validados antes de deduplicar; flag não booleana falha
  com `strict_payload_invalid`.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-11-04 — revisar e iniciar diagnóstico | reforçado | recibo persistido não é sobrescrito por replay divergente |
| US-13-01 — deduplicar comando | reforçado | mesma chave mantém uma única preparação local |

## Testes

```text
python -m pytest -q tests/test_onboarding_flow.py tests/test_case_lifecycle.py tests/test_diagnostic_review.py
77 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
162 passed
```

## Limitações e revisão

- `strict_payload` é opt-in para compatibilidade com receipts legados; o
  serviço deve habilitá-lo em retries que exigem idempotência forte.
- A persistência continua responsabilidade do adapter; este módulo só produz
  contrato local e não chama Amazon, Supabase ou LLM.
