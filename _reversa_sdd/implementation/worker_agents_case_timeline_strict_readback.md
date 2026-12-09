# Worker agents — readback estrito da timeline de casos (SPEC-06 / SPEC-13 / SPEC-44)

## Entrega

- `paginate_case_timeline` ganhou `strict_evidence` opcional.
- Em modo estrito, todas as páginas do histórico são validadas antes do corte
  por cursor. Referências desconhecidas, inválidas, fora do escopo ou em
  quarentena/arquivo/descarte falham fechado, mesmo quando o cursor solicitado
  apontaria para outro evento.
- A resposta inclui `evidence_validation: strict|legacy`; o modo legado mantém
  a projeção anterior para snapshots históricos.

## Histórias atendidas

| História | Estado | Evidência |
| --- | --- | --- |
| US-13-03 — acompanhar plano, bloqueios e histórico | reforçado | timeline paginada não oculta evidência inválida por cursor |
| US-13-04 — encerrar/reabrir com evidência | reforçado | readback estrito reaplica status e escopo dos vínculos |

## Testes

```text
python -m pytest -q tests/test_case_lifecycle.py tests/test_diagnostic_review.py
49 passed

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
147 passed
```

## Limitações e revisão

- `strict_evidence` é opt-in para preservar consumidores de snapshots legados;
  a camada de serviço deve habilitá-lo em leituras que sustentem decisões.
- A validação usa somente `case.evidence_links` já fornecido; não consulta
  Supabase, Amazon, LLM ou outra fonte externa.
- A validação percorre todos os eventos antes de paginar, evitando que um
  cursor contorne a barreira de evidência.
