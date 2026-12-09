# Worker agents — estimativa não é observação completa (SPEC-35 / SPEC-21)

## Entrega

- `assess_series_quality` classifica séries com status `estimated` como
  `inconclusive` e adiciona `estimated_observation` às lacunas.
- Relatórios que dependem dessa qualidade não podem sair como comparação pronta
  apenas porque há um valor numérico estimado.
- Status `available` e zero observado permanecem prontos; `missing`, `stale`,
  `partial` e `not_calculable` mantêm suas barreiras existentes.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| SPEC-35 — inteligência e experimentação | reforçado | estimativa não é promovida a observação completa |
| US-21-02 — relatório operacional | reforçado | cobertura parcial é exposta antes de exportar conclusão |

## Testes

```text
python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py
21 passed

python -m pytest -q tests/test_analysis_quality.py tests/test_result_reports.py tests/test_onboarding_flow.py tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
185 passed
```

## Limitações e revisão

- A classificação não invalida o valor estimado; apenas impede tratá-lo como
  cobertura completa sem evidência adicional.
- Nenhuma mutação ou integração externa foi executada.
