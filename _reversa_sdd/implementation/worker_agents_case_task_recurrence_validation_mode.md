# Worker agents — modo de evidência em tasks e recorrências (SPEC-06/SPEC-13)

## Objetivo

Propagar a distinção `strict|legacy` para todas as decisões de lifecycle que
aceitam evidência, permitindo auditoria consistente sem conceder autorização.

## Entregas

- `src/team_amazon/case_lifecycle.py`: envelopes de `update_case_task`,
  `verify_case_task`, `record_case_recurrence`,
  `prepare_recurrence_follow_up` e `reopen_case` incluem
  `evidence_validation`.
- `tests/test_case_lifecycle.py`: readback estrito confirma o marcador; os
  fluxos existentes permanecem compatíveis.

## Histórias cobertas

- US-06-03/US-06-04: decisões e follow-ups de caso rastreáveis quanto à prova.
- US-13-02: tasks/recorrências distinguem fallback legado de validação local.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py tests/test_case_learning.py
44 passed in 0.27s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
144 passed in 0.40s
```

## Limitações e autorização

O marcador é informativo; autorização, auditoria persistida e ativação do modo
estrito continuam no serviço raiz. Nenhuma integração externa, credencial,
Supabase ou Amazon foi usada.
