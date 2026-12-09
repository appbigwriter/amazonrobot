# Worker agents — contexto de fontes e produtos no onboarding (SPEC-11 / US-11-02)

## Entrega

- Produtos vinculados agora validam `operation_id`, `account_id` e
  `marketplace_id` quando fornecidos, rejeitando escopo estrangeiro.
- Fontes passaram a aplicar a mesma barreira; arquivo/relatório de outra conta,
  operação ou marketplace retorna `source_context_mismatch`.
- Vínculos persistidos carregam o contexto autorizado da sessão, preservando
  origem sem misturar SKUs ou fontes entre operações.
- `add_onboarding_product` também falha de forma sanitizada para sessão inválida.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-11-02 — mapear fontes e produtos iniciais | reforçado | escopo completo é validado e preservado em cada vínculo |
| US-11-01 — salvar operação e progresso | reforçado | progresso não incorpora origem de outra conta/marketplace |

## Testes

```text
python -m pytest -q tests/test_onboarding_flow.py
16 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
164 passed
```

## Limitações e revisão

- Contexto ausente no registro da sessão continua sendo lacuna de onboarding;
  não é inferido a partir do produto ou da fonte.
- A barreira é local e não consulta Amazon, Supabase ou LLM.
