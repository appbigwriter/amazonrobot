# Worker agents — valores numéricos finitos em análise de mudança (SPEC-35)

## Entrega

- `evaluate_change` rejeita bool, texto, `NaN`, infinito e demais valores não
  finitos com `change_value_invalid`.
- Valores ausentes continuam retornando inconclusivo com `missing_value`; não
  há coerção silenciosa nem direção inventada.
- A barreira ocorre antes do cálculo de delta e mantém a comparação
  observacional, sem alegação causal.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | série não produz delta a partir de valores inválidos |
| US-16-03 — acompanhar gasto e ajustes | reforçado | métrica inválida bloqueia decisão antes de qualquer ajuste |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py
13 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
177 passed
```

## Limitações e revisão

- A função aceita tipos numéricos suportados pelo runtime sem arredondar ou
  converter; validação de unidade/currency permanece contrato separado.
- Nenhuma API, Amazon, Supabase ou LLM é consultada.
