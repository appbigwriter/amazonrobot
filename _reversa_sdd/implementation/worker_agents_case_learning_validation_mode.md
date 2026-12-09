# Worker agents — modo de validação no learning (SPEC-25)

## Objetivo

Tornar explícito no envelope de consolidação se as referências passaram pela
barreira estrita ou pelo caminho legado de compatibilidade.

## Entregas

- `src/team_amazon/case_learning.py`: resultado inclui
  `evidence_validation: strict|legacy`.
- `tests/test_case_learning.py`: caminho estrito confirma o marcador no
  envelope, além das barreiras de escopo/estado existentes.

## Histórias cobertas

- US-25-04: decisão de aprendizado rastreável quanto à qualidade da evidência.
- PRD-RF-05/42: consumidor distingue dado estritamente verificado de fallback.

## Verificação

```text
python -m pytest -q tests/test_case_learning.py
8 passed in 0.08s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
144 passed in 0.35s
```

## Limitações e autorização

`legacy` continua disponível para adapters incompletos; produção deve preferir
`strict` antes de persistir aprendizado. Nenhuma integração externa, credencial,
Supabase ou Amazon foi usada.
