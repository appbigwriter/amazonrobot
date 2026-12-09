# Worker agents — escopo de fato em contradições estritas (SPEC-13 / SPEC-25)

## Entrega

- `resolve_contradiction(..., strict_evidence=True)` agora limita as referências
  aceitas aos fatos que compõem a contradição selecionada; evidência válida de
  outro campo não sustenta a escolha.
- O parâmetro `strict_evidence` passou a exigir booleano, evitando que valores
  truthy acidentais ativem um modo de autorização diferente do solicitado.
- O modo legado continua aceitando o contrato anterior; nenhum dispatch ou
  mutação externa é executado.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | decisão de contradição exige prova dos fatos conflitantes |
| US-13-04 — encerrar/reabrir com evidência | reforçado | flag estrita tem contrato de tipo e falha fechado |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py tests/test_case_lifecycle.py
54 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
152 passed
```

## Limitações e revisão

- A checagem estrita depende de fatos e `evidence_records` preservados no
  snapshot da revisão; ausência continua sendo erro, nunca inferência.
- A validação não consulta Supabase, Amazon ou LLM.
- Alterações concorrentes de UI permaneceram fora do commit.
