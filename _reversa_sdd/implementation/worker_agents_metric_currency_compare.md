# Worker agents — currency no comparador de métricas (SPEC-05)

## Entrega

- `metrics.compare` valida `currency` e `previous_currency` como códigos
  textuais de três letras maiúsculas antes de comparar.
- Currency malformada falha com `currency_invalid`; mismatch entre códigos
  válidos continua retornando bloqueio explícito.
- A comparação não converte moeda nem infere FX.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-05 — métricas rastreáveis | reforçado | comparação rejeita currency estruturalmente inválida |
| US-18-03 — comparar preço e logística | reforçado | resultado monetário não mistura códigos malformados |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
24 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
191 passed
```

## Limitações e revisão

- Valida apenas formato; conversão cambial, período e origem permanecem
  responsabilidade dos contratos superiores.
- Nenhuma integração externa foi executada.
