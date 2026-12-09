# Worker agents — registro imutável de definições métricas (SPEC-05)

## Entrega

- `MetricDictionary.register` rejeita definição que não seja
  `MetricDefinition` ou contenha campos vazios/não textuais.
- Repetir a mesma definição é idempotente; registrar o mesmo nome com fórmula,
  denominador, escopo ou fonte divergente retorna `metric_definition_conflict`.
- O registry não sobrescreve silenciosamente semântica já usada por métricas.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-05 — métricas rastreáveis | reforçado | definições incompatíveis não substituem cálculo existente |
| US-12-01 — exibir indicadores rastreáveis | reforçado | nome de métrica mantém contrato único de fórmula/escopo |

## Testes

```text
python -m pytest -q tests/test_metrics.py tests/test_platform_runtime.py
24 passed

python -m pytest -q tests/test_metrics.py tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
191 passed
```

## Limitações e revisão

- O registry é local em memória; persistência e governança de versões ficam no
  adapter superior.
- Não há inferência de fórmula nem chamadas externas.
