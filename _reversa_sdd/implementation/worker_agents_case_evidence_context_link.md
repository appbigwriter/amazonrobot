# Worker agents — contexto preservado no vínculo de evidência (SPEC-06/SPEC-13)

## Objetivo

Impedir que um vínculo de evidência perca sua conta/marketplace/operação de
origem antes da validação estrita do caso.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `link_case_evidence` valida campos de
  contexto opcionais contra o caso e os preserva no vínculo; divergência gera
  `evidence_scope_denied`.
- `tests/test_case_lifecycle.py`: cobertura de vínculo estrangeiro recusado e
  vínculo com contexto igual preservado e validado estritamente.

## Histórias cobertas

- US-13-02: evidência vinculada mantém origem e escopo verificáveis.
- US-06-03/US-06-04: decisões e recorrências não aceitam vínculo estrangeiro.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
32 passed in 0.14s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
139 passed in 0.35s
```

## Limitações e autorização

Campos de contexto continuam opcionais para compatibilidade com fontes antigas;
o serviço raiz deve fornecê-los quando disponíveis e validar autorização do
ator. Nenhuma persistência externa, credencial, Supabase ou Amazon foi usada.
