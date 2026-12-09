# Worker agents — preflight de descarte (SPEC-04/SPEC-07)

## Objetivo

Separar a avaliação de política da mutação de retenção. Integrações podem
consultar elegibilidade, estado atual e checksum sem descartar nem simular
sucesso externo.

## Entregas

- `src/team_amazon/evidence.py`: `EvidenceStore.evaluate_discard` valida ID,
  escopo e sinais booleanos; retorna `retained`, `eligible` ou
  `already_discarded` com `external_mutation=False`.
- `request_discard` reutiliza o preflight e só altera estado quando elegível,
  preservando o contrato idempotente anterior.
- `tests/test_evidence_contracts.py`: cobertura de preflight não mutante,
  elegibilidade, retenção e repetição após descarte.

## Histórias cobertas

- US-04-04: retenção com barreira explícita antes do descarte.
- US-07-03: decisão determinística separada da execução de mutação.
- PRD-RF-08: não concluir operação por resposta de preflight; a transição
  ainda registra lifecycle e checksum.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py tests/test_platform_runtime.py
41 passed in 0.24s

python -m pytest -q tests/test_evidence_contracts.py tests/test_onboarding_flow.py tests/test_diagnostic_review.py tests/test_case_learning.py tests/test_case_lifecycle.py tests/test_publication_reconciliation.py tests/test_listing_actions.py tests/test_product_dossier.py tests/test_platform_runtime.py
133 passed in 0.37s
```

## Limitações e autorização

O preflight não substitui autorização de papel nem política legal; o serviço
raiz deve persistir decisão e ator antes da mutação. Nenhuma integração externa,
credencial, Supabase ou Amazon foi usada.
