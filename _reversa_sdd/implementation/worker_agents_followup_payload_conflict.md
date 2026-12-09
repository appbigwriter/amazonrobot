# Worker agents — conflito de payload no follow-up (SPEC-06)

## Objetivo

Distinguir retry idempotente de tentativa de reaproveitar uma recorrência com
owner ou ação diferentes no modo estrito.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `prepare_recurrence_follow_up` compara
  owner/ação do follow-up existente quando `strict_evidence=True`; divergência
  retorna `recurrence_follow_up_payload_conflict` sem nova versão/evento.
- `tests/test_case_lifecycle.py`: cobertura de retry idêntico e conflito de
  owner/ação.

## Histórias cobertas

- US-06-04: follow-up idempotente e sem dispatch implícito.
- US-07-02: payload divergente encaminhado como conflito.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
36 passed in 0.18s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
143 passed in 0.37s
```

## Limitações e autorização

A comparação é opt-in no follow-up; o serviço raiz deve habilitar modo estrito
e persistir conflitos/auditoria. Nenhuma integração externa, credencial,
Supabase ou Amazon foi usada.
