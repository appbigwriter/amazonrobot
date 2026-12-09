# Worker agents — estados de evidência no aprendizado (SPEC-25)

## Objetivo

Distinguir evidência com estado desconhecido de evidência conhecida, porém
retida, para diagnóstico honesto na consolidação estrita.

## Entregas

- `src/team_amazon/case_learning.py`: estado fora do contrato retorna
  `evidence_status_invalid`; `quarantined/archived/discarded` permanecem
  `evidence_not_usable`.
- `tests/test_case_learning.py`: regressão com estado desconhecido.

## Histórias cobertas

- US-25-04: aprendizado confirmado somente com evidência de estado conhecido.
- US-13-02: retenção não é confundida com dado malformado.

## Verificação

```text
python -m pytest -q tests/test_case_learning.py
8 passed in 0.10s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
144 passed in 0.34s
```

## Limitações e autorização

Aplicável no modo estrito opt-in; o serviço raiz deve habilitá-lo antes de
persistir aprendizado. Nenhuma integração externa, credencial, Supabase ou
Amazon foi usada.
