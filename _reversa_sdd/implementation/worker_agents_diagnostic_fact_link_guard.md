# Worker agents — vínculo estrito entre readback e fato diagnóstico (SPEC-13 / SPEC-25)

## Entrega

- O validador estrito de `diagnostic_review` agora exige que cada referência
  usada para resolver hipótese/contradição esteja também anexada a pelo menos
  um fato do review.
- A referência continua precisando aparecer no agregado da revisão, em
  `evidence_records`, possuir status `active`/`validated` e respeitar o
  contexto. Alterar apenas o agregado não injeta evidência em um diagnóstico.
- Snapshots malformados de fatos falham fechado (`facts_invalid` ou
  `fact_must_be_object`); o modo legado permanece compatível.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | resolução estrita exige vínculo efetivo com fato observado |
| US-25-04 — consolidar aprendizado com base local | reforçado | revisão não confirma hipótese com referência apenas agregada/adulterada |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
52 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
150 passed
```

## Limitações e revisão

- A validação continua opt-in por `strict_evidence=True` para preservar
  snapshots legados.
- O review precisa receber `evidence_records` locais; ausência não é inferida
  nem convertida em confirmação.
- Nenhuma fonte externa, API, Supabase, Amazon ou LLM é consultada.
