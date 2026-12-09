# Worker agents — inputs não negativos para margem (SPEC-33 / SPEC-05)

## Entrega

- `calculate_margin` rejeita receita ou custos negativos com
  `metric_value_invalid`.
- Resultado de margem ainda pode ser negativo quando custos válidos excedem a
  receita; somente os inputs deixam de representar sinais inválidos.
- Finitude, identidade de custos, ausência e status estimado permanecem
  explícitos.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-18-02 — compor modelo de custos | reforçado | entradas econômicas negativas não são tratadas como custo/receita válida |
| SPEC-33 — finanças e precificação | reforçado | margem deficitária legítima é distinta de input negativo inválido |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
24 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
191 passed
```

## Limitações e revisão

- A função não infere impostos, FX ou lucro garantido; valida apenas sinais e
  finitude dos valores declarados.
- Nenhuma integração externa foi executada.
