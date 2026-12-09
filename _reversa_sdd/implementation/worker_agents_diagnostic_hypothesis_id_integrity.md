# Worker agents — integridade de IDs de hipóteses diagnósticas (SPEC-13)

## Entrega

- `prepare_review` agora rejeita `hypothesis_id` duplicado com
  `hypothesis_id_duplicate`.
- Isso evita que uma resolução por ID escolha silenciosamente a primeira
  hipótese de um snapshot ambíguo.
- IDs gerados para hipóteses textuais continuam determinísticos e únicos; o
  modo legado não é alterado para snapshots válidos.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | review não pode conter alvos de resolução ambíguos |
| US-25-03 — orquestrar investigação | reforçado | erro explícito antes de qualquer atualização de hipótese |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
57 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
155 passed
```

## Limitações e revisão

- A validação cobre o snapshot local recebido; persistência e autorização
  continuam responsabilidade da camada de serviço.
- Nenhuma chamada externa ou mutação de Amazon/Supabase/LLM foi realizada.
