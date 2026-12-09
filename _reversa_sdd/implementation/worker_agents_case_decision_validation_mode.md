# Worker agents — modo de evidência nas decisões de caso (SPEC-06/SPEC-13)

## Objetivo

Tornar auditável se findings e transições usaram a barreira estrita ou o
caminho legado de compatibilidade.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `record_finding` e `transition_case`
  retornam `evidence_validation: strict|legacy` no envelope resultante.
- `tests/test_case_lifecycle.py`: cobertura dos marcadores strict e legacy.

## Histórias cobertas

- US-06-03: decisão de caso rastreável quanto à qualidade da prova.
- US-13-02: findings preservam distinção entre evidência resolvida e fallback.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py tests/test_case_learning.py
44 passed in 0.17s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
144 passed in 0.34s
```

## Limitações e autorização

O marcador não concede permissão nem substitui auditoria persistida; o serviço
raiz deve habilitar strict e registrar ator/contexto. Nenhuma integração
externa, credencial, Supabase ou Amazon foi usada.
