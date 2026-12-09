# Worker agents — readback estrito em revisão diagnóstica (SPEC-13 / SPEC-25)

## Entrega

- `src/team_amazon/diagnostic_review.py` passou a aceitar `evidence_records` no
  snapshot da revisão. O modo legado preserva o contrato anterior, enquanto
  `strict_evidence=True` exige readback local por referência.
- Resoluções de hipótese e contradição agora rejeitam status ausente/inválido,
  evidência arquivada, descartada ou em quarentena e escopo divergente. O
  retorno bem-sucedido identifica `evidence_validation: strict|legacy`.
- A validação não chama Amazon, LLM, Supabase ou qualquer mutação externa; ela
  somente lê o snapshot fornecido e falha fechado quando não há prova suficiente.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-02 — relacionar hipóteses e evidências | reforçado | referências estritas precisam de registro de readback utilizável e escopo do caso |
| US-13-04 — encerrar/reabrir com evidência | reforçado | confirmação diagnóstica não usa status de evidência não utilizável |

## Testes

```text
python -m pytest -q tests/test_diagnostic_review.py
12 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
146 passed
```

## Limitações e revisão

- `strict_evidence` é opt-in para não quebrar snapshots já persistidos no modo
  legado; a camada de serviço deve habilitá-lo quando possuir readback local.
- `evidence_records` é um snapshot fornecido pelo chamador, não uma consulta
  implícita a um banco. Ausência de registro permanece `evidence_status_unknown`.
- Nenhuma publicação, alteração de catálogo, Ads ou chamada externa é feita.
- Idempotência e versão concorrente continuam protegidas pelo
  `expected_version` já existente.
