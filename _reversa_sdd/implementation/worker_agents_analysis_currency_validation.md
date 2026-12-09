# Worker agents — validação de moeda em séries analíticas (SPEC-35)

## Entrega

- `assess_series_quality` exige currency textual de três letras maiúsculas
  quando fornecida.
- Número, objeto, string vazia ou código malformado falha com
  `currency_invalid`, em vez de virar texto e parecer compatível.
- Comparações válidas de BRL/USD e ausência explícita de currency continuam
  preservadas conforme o contrato anterior.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | moeda inválida não entra em série ou comparação |
| US-18-02 — compor modelo de custos | reforçado | qualidade de análise não mascara moeda malformada |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py
21 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
185 passed
```

## Limitações e revisão

- O formato é validação de código, não conversão cambial; nenhuma FX ou
  inferência de moeda é realizada.
- Nenhuma integração externa foi chamada.
