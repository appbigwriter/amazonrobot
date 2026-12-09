# Worker agents — vínculo explícito de evidência à hipótese (SPEC-13 / SPEC-25)

## Entrega

- `prepare_review` preserva `evidence_refs` fornecidos em hipóteses objeto e
  inclui essas referências no agregado do review.
- Em resolução estrita, uma referência pode ser sustentada por vínculo
  explícito na hipótese ou por fato observado; sempre exige readback utilizável
  e escopo correto.
- IDs duplicados continuam rejeitados e nenhum vínculo é inventado para
  hipóteses textuais sem referências.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | vínculo hipótese↔evidência é preservado e usado na resolução estrita |
| US-25-04 — consolidar aprendizado fundamentado | reforçado | resolução não descarta refs explícitas nem confirma sem readback |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
58 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
156 passed
```

## Limitações e revisão

- Vínculos de hipótese são dados do snapshot recebido; o módulo não consulta
  fontes externas nem valida conteúdo do arquivo fora do registro de status,
  escopo e referências.
- O modo estrito permanece opt-in para compatibilidade com reviews legados.
