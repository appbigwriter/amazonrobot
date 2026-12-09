# Worker agents — identidade do registro de readback diagnóstico (SPEC-13)

## Entrega

- A validação estrita de `diagnostic_review` compara a chave/ref usada na
  resolução com `evidence_id` ou `id` declarado no registro, quando presente.
- Alias divergente falha com `evidence_record_mismatch`; o módulo não aceita
  um registro de outra fonte apenas porque possui status utilizável.
- Registros sem campo de ID continuam compatíveis quando a chave do mapa é a
  única identidade disponível.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | readback precisa manter identidade estável da referência |
| US-25-04 — consolidar aprendizado fundamentado | reforçado | alias adulterado não sustenta resolução estrita |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
59 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
157 passed
```

## Limitações e revisão

- A checagem opera apenas sobre o snapshot local fornecido; não consulta banco
  nem reidrata registros externos.
- O campo de ID é opcional para compatibilidade, mas quando fornecido deve ser
  consistente com a referência usada.
