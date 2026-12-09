# Worker agents — evidência estrita no dispatch de casos (SPEC-06 / SPEC-13 / SPEC-25)

## Entrega

- `prepare_case_dispatch` ganhou `strict_evidence` opcional e marca o modo de
  validação na resposta.
- O modo estrito revalida `completion_evidence_refs` e
  `verification_evidence_refs` de cada tarefa contra os vínculos locais antes
  de montar o plano.
- Uma tarefa marcada `verified=True` sem evidência de verificação é rejeitada
  com `verification_evidence_required`; uma referência desconhecida/status não
  utilizável falha fechado.
- O modo legado permanece disponível para snapshots antigos, sem chamadas ou
  mutações externas.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-03 — acompanhar plano/bloqueios | reforçado | dispatch não confia em `verified` sem readback vinculada |
| US-25-03 — orquestrar próximo passo | reforçado | plano estrito valida provas de conclusão e verificação antes da projeção |

## Testes

```text
python -m pytest -q tests/test_case_lifecycle.py tests/test_diagnostic_review.py
51 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
149 passed
```

## Limitações e revisão

- `strict_evidence` é opt-in para não quebrar projeções de snapshots legados;
  o serviço deve habilitá-lo para decisões operacionais.
- A função só usa `case.evidence_links` e campos de readback já persistidos;
  não consulta Supabase, Amazon ou LLM.
- O plano continua sendo declarativo e autorizado, nunca executa tarefas.
