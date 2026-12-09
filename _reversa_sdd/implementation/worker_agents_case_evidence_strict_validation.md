# Worker agents — validação estrita de evidência em casos (SPEC-06/SPEC-13)

## Objetivo

Oferecer uma barreira explícita para decisões que exigem prova local: cada
referência precisa estar vinculada ao caso, em estado `active`/`validated` e,
quando informado, no mesmo contexto de operação, conta e marketplace.

## Entregas

- `src/team_amazon/case_lifecycle.py`: `validate_case_evidence_refs` retorna
  `usable` ou `missing` sem mutação; rejeita referências não vinculadas,
  quarentenadas/arquivadas/descartadas, estados inválidos e escopo estrangeiro.
- `tests/test_case_lifecycle.py`: cobertura de ID desconhecido, vínculo ativo,
  escopo divergente, quarentena e lista vazia.

## Histórias cobertas

- US-13-02: relacionar hipótese e evidência utilizável.
- US-06-03: exigir evidência adequada antes de conclusão/reabertura.
- PRD-RF-39/42: preservar contexto e origem verificável.

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
27 passed in 0.13s

python -m pytest -q tests/test_evidence_contracts.py tests/test_case_lifecycle.py tests/test_case_learning.py tests/test_diagnostic_review.py tests/test_onboarding_flow.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
134 passed in 0.36s
```

## Limitações e autorização

O validador é opt-in para preservar consumidores legados que recebem IDs ainda
não resolvidos pelo adapter. O serviço raiz deve chamá-lo antes de confirmar
hipóteses/transições e persistir a decisão. Nenhuma integração externa,
credencial, Supabase ou Amazon foi acessada.
