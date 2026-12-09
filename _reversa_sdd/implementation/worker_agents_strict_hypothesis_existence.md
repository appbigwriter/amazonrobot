# Worker agents — hipótese existente no vínculo estrito (SPEC-13)

## Objetivo

Garantir que uma referência de evidência não seja considerada utilizável para
uma hipótese inexistente no caso.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `validate_case_evidence_refs` confirma a
  existência da hipótese quando `hypothesis_id` é fornecido, antes de retornar
  `usable`.
- `tests/test_case_lifecycle.py`: regressão para ID de hipótese inexistente.

## Histórias cobertas

- US-13-02: evidência e hipótese precisam existir no mesmo caso.
- US-06-03: confirmação estrita falha fechada antes de qualquer decisão.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
36 passed in 0.14s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
143 passed in 0.37s
```

## Limitações e autorização

A exigência continua aplicada pelo modo estrito opt-in; o serviço raiz deve
ativá-la antes de confirmar ou fechar casos. Nenhuma integração externa,
credencial, Supabase ou Amazon foi usada.
