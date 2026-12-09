# Worker agents — existência da hipótese no vínculo estrito (SPEC-13)

## Objetivo

Impedir que o validador retorne `usable` para uma hipótese inexistente no caso,
mesmo quando o vínculo de evidência possuir o mesmo ID textual.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `validate_case_evidence_refs` confirma
  `hypothesis_id` contra a coleção de hipóteses antes de validar vínculos.
- `tests/test_case_lifecycle.py`: regressão de hipótese inexistente.

## Histórias cobertas

- US-13-02: decisão só referencia hipótese presente no caso.
- US-06-03: confirmação estrita falha fechada para objeto inexistente.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
36 passed in 0.14s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
143 passed in 0.37s
```

## Limitações e autorização

A validação permanece opt-in nos fluxos legados; serviços de produção devem
ativar modo estrito antes de registrar decisões. Nenhuma integração externa,
credencial, Supabase ou Amazon foi usada.
